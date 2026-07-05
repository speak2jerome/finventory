"""Services for the read-only DB console.

Two services:

* ``DBConsoleAccessService`` — owns the OTP-gated session lifecycle
  (request → verify → use → revoke).

* ``DBConsoleQueryService`` — owns query execution against a fresh
  read-only database connection. Defence-in-depth: queries are first
  sanitised by ``security.sanitize_query``, then wrapped in a
  paginating SELECT, then executed on a connection where the engine
  itself refuses any write.
"""
from __future__ import annotations

import logging
import sqlite3
import time
from typing import Any

from django.conf import settings

from apps.db_console.models import (
    DBConsoleAccessOTP,
    DBConsoleAccessSession,
    DBConsoleQuery,
)
from apps.db_console.security import (
    DEFAULT_ROW_LIMIT,
    MAX_ROW_LIMIT,
    QueryRejected,
    STATEMENT_TIMEOUT_MS,
    sanitize_query,
    wrap_with_pagination,
)

logger = logging.getLogger(__name__)


class DBConsoleAccessService:
    """OTP gate for entering the console + session validation."""

    @staticmethod
    def request_access(user, *, requested_ip: str | None = None) -> int:
        """Issue a fresh OTP and email it. Returns the TTL in minutes.

        Raises ``ValueError`` if the user is currently locked out.
        """
        from apps.core.email_service import _brand_context, _send

        lockout = DBConsoleAccessOTP.get_active_lockout(user)
        if lockout is not None:
            from django.utils import timezone
            secs = (lockout.locked_until - timezone.now()).total_seconds()
            mins = max(1, int(secs // 60) + 1)
            raise ValueError(
                f"Too many incorrect attempts. Please try again in "
                f"{mins} minute{'s' if mins != 1 else ''}."
            )

        record, code = DBConsoleAccessOTP.issue(user=user, requested_ip=requested_ip)
        brand = _brand_context()
        ctx = {
            "first_name": user.first_name or user.email,
            "code": code,
            "ttl_minutes": DBConsoleAccessOTP.OTP_TTL_MINUTES,
            **brand,
        }
        _send(
            subject=f"{brand['site_name']} DB console code: {code}",
            template_name="db_console_otp",
            context=ctx,
            recipient=user.email,
        )
        return DBConsoleAccessOTP.OTP_TTL_MINUTES

    @staticmethod
    def confirm_access(user, *, otp: str, granted_ip: str | None = None) -> str:
        """Verify the OTP and return a fresh client_token on success.

        Raises ``ValueError`` on any failure.
        """
        normalized = (otp or "").strip()
        if not normalized.isdigit() or len(normalized) != 6:
            raise ValueError("OTP must be 6 digits.")

        record = (
            DBConsoleAccessOTP.objects.filter(user=user, used_at__isnull=True)
            .order_by("-created_at")
            .first()
        )
        if record is None:
            raise ValueError("No DB console access request found. Please start over.")

        if not record.is_valid():
            if record.is_locked() or record.attempts >= record.MAX_ATTEMPTS:
                raise ValueError(
                    f"Too many incorrect attempts. Please try again in "
                    f"{record.LOCKOUT_MINUTES} minutes."
                )
            raise ValueError("This code has expired. Please request a new one.")

        if record.otp_hash != DBConsoleAccessOTP.hash_otp(normalized):
            record.register_attempt()
            if record.attempts >= record.MAX_ATTEMPTS:
                raise ValueError(
                    f"Too many incorrect attempts. Please try again in "
                    f"{record.LOCKOUT_MINUTES} minutes."
                )
            remaining = record.MAX_ATTEMPTS - record.attempts
            raise ValueError(
                f"Incorrect code. {remaining} attempt{'s' if remaining != 1 else ''} remaining."
            )

        record.mark_used()
        session = DBConsoleAccessSession.issue(user=user, granted_ip=granted_ip)
        return session.client_token

    @staticmethod
    def validate_session(user, client_token: str) -> DBConsoleAccessSession:
        """Look up + validate a session token. Raises ValueError if invalid."""
        if not client_token:
            raise ValueError("Missing DB console session token.")
        try:
            session = DBConsoleAccessSession.objects.get(
                client_token=client_token, user=user,
            )
        except DBConsoleAccessSession.DoesNotExist:
            raise ValueError("DB console session not found.")
        if not session.is_valid():
            raise ValueError(
                "DB console session has expired or been revoked. "
                "Please request a new code."
            )
        session.touch()
        return session

    @staticmethod
    def revoke_session(user, client_token: str) -> None:
        """Best-effort revoke. Silent if the token is unknown."""
        DBConsoleAccessSession.objects.filter(
            user=user, client_token=client_token,
        ).update(revoked_at=__import__("django.utils.timezone", fromlist=["now"]).now())


class DBConsoleQueryService:
    """Execute sanitised, paginated, read-only SELECTs against the live DB."""

    @staticmethod
    def schema_introspection() -> dict:
        """Return a dict of {table_name: [column_name, ...]} for the
        configured database. Used by the frontend autocomplete.
        """
        engine = settings.DATABASES["default"]["ENGINE"]
        if "sqlite" in engine:
            return DBConsoleQueryService._sqlite_schema()
        if "postgresql" in engine or "postgres" in engine:
            return DBConsoleQueryService._postgres_schema()
        return {}

    @staticmethod
    def _sqlite_schema() -> dict:
        path = settings.DATABASES["default"]["NAME"]
        out: dict[str, list[str]] = {}
        conn = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
        try:
            cur = conn.cursor()
            cur.execute(
                "SELECT name FROM sqlite_master "
                "WHERE type='table' AND name NOT LIKE 'sqlite_%' "
                "ORDER BY name"
            )
            tables = [r[0] for r in cur.fetchall()]
            for t in tables:
                cur.execute(f"PRAGMA table_info({t})")
                out[t] = [r[1] for r in cur.fetchall()]
        finally:
            conn.close()
        return out

    @staticmethod
    def _postgres_schema() -> dict:
        # Lazy import so SQLite-only dev environments don't crash.
        try:
            import psycopg2
        except ImportError:
            return {}

        db = settings.DATABASES["default"]
        conn = psycopg2.connect(
            host=db.get("HOST") or "localhost",
            port=db.get("PORT") or 5432,
            user=db.get("USER") or "postgres",
            password=db.get("PASSWORD") or "",
            dbname=db["NAME"],
        )
        try:
            cur = conn.cursor()
            cur.execute(
                """
                SELECT table_name, column_name
                FROM information_schema.columns
                WHERE table_schema = 'public'
                ORDER BY table_name, ordinal_position
                """
            )
            out: dict[str, list[str]] = {}
            for table, col in cur.fetchall():
                out.setdefault(table, []).append(col)
            return out
        finally:
            conn.close()

    @classmethod
    def execute(
        cls,
        *,
        user,
        sql: str,
        page: int = 1,
        page_size: int = DEFAULT_ROW_LIMIT,
    ) -> dict:
        """Sanitise → paginate → execute → return rows + history row.

        Returns a dict of:
            {
                "columns": [...],
                "rows": [[...], ...],
                "row_count": int,
                "page": int,
                "page_size": int,
                "duration_ms": int,
                "truncated": bool,
            }
        """
        page = max(1, int(page or 1))
        page_size = max(1, min(int(page_size or DEFAULT_ROW_LIMIT), MAX_ROW_LIMIT))
        offset = (page - 1) * page_size

        # ---- Layer 1-5: sanitiser ------------------------------------------
        try:
            cleaned = sanitize_query(sql)
        except QueryRejected as exc:
            DBConsoleQuery.record(
                user=user, sql=sql or "", status=DBConsoleQuery.STATUS_BLOCKED,
                error=str(exc),
            )
            raise

        wrapped = wrap_with_pagination(cleaned, limit=page_size, offset=offset)

        # ---- Layer 6: read-only engine session -----------------------------
        engine = settings.DATABASES["default"]["ENGINE"]
        started = time.monotonic()
        columns: list[str] = []
        rows: list[list[Any]] = []
        try:
            if "sqlite" in engine:
                columns, rows = cls._exec_sqlite(wrapped)
            elif "postgresql" in engine or "postgres" in engine:
                columns, rows = cls._exec_postgres(wrapped)
            else:
                raise QueryRejected(f"Unsupported database engine: {engine}")
        except QueryRejected:
            raise
        except Exception as exc:
            duration_ms = int((time.monotonic() - started) * 1000)
            DBConsoleQuery.record(
                user=user, sql=cleaned, status=DBConsoleQuery.STATUS_ERROR,
                error=str(exc), duration_ms=duration_ms,
            )
            raise QueryRejected(f"Query failed: {exc}")

        duration_ms = int((time.monotonic() - started) * 1000)
        DBConsoleQuery.record(
            user=user, sql=cleaned, status=DBConsoleQuery.STATUS_SUCCESS,
            row_count=len(rows), duration_ms=duration_ms,
            truncated=len(rows) >= page_size,
        )
        return {
            "columns": columns,
            "rows": rows,
            "row_count": len(rows),
            "page": page,
            "page_size": page_size,
            "duration_ms": duration_ms,
            "truncated": len(rows) >= page_size,
        }

    # ---------------------------------------------------------- engine impls

    @staticmethod
    def _exec_sqlite(sql: str) -> tuple[list[str], list[list[Any]]]:
        path = settings.DATABASES["default"]["NAME"]
        # ``mode=ro`` opens the file READ ONLY at the OS level — even
        # PRAGMA is constrained. Combined with PRAGMA query_only=ON
        # this is the strongest isolation SQLite supports.
        conn = sqlite3.connect(f"file:{path}?mode=ro", uri=True, timeout=10)
        try:
            cur = conn.cursor()
            cur.execute("PRAGMA query_only = ON;")
            # SQLite has no native statement_timeout, but we wrap the
            # entire connection in a Python-level interrupt: register
            # a busy timeout so we don't block forever on locks.
            conn.execute(f"PRAGMA busy_timeout = {STATEMENT_TIMEOUT_MS};")
            cur.execute(sql)
            columns = [d[0] for d in cur.description] if cur.description else []
            rows = [list(r) for r in cur.fetchall()]
            return columns, rows
        finally:
            conn.close()

    @staticmethod
    def _exec_postgres(sql: str) -> tuple[list[str], list[list[Any]]]:
        try:
            import psycopg2
        except ImportError as exc:
            raise QueryRejected(
                "psycopg2 is not installed. Install it via requirements/base.txt."
            ) from exc

        db = settings.DATABASES["default"]
        conn = psycopg2.connect(
            host=db.get("HOST") or "localhost",
            port=db.get("PORT") or 5432,
            user=db.get("USER") or "postgres",
            password=db.get("PASSWORD") or "",
            dbname=db["NAME"],
        )
        try:
            conn.set_session(readonly=True, autocommit=False)
            cur = conn.cursor()
            cur.execute(f"SET statement_timeout = {STATEMENT_TIMEOUT_MS};")
            cur.execute(sql)
            columns = [d.name for d in cur.description] if cur.description else []
            rows = [list(r) for r in cur.fetchall()]
            conn.rollback()  # never commit anything
            return columns, rows
        finally:
            conn.close()
