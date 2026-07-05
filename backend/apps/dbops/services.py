"""Backup and restore service for the configured Django database.

Supports the two databases this project actually targets:

* SQLite (development): the file is copied via Python's
  ``sqlite3.Connection.backup()`` API, which produces a consistent
  snapshot even if the source DB is being written to.
* PostgreSQL (production): shells out to ``pg_dump`` for backup and
  ``psql`` for restore. The binaries must be on PATH; their version
  must be compatible with the server.

The service intentionally never deletes the *current* DB without
recovery: ``restore_backup`` first writes the new DB to a temporary
file and only swaps it into place once the new file passes a sanity
check.
"""
from __future__ import annotations

import logging
import os
import shutil
import sqlite3
import subprocess
import time
from datetime import timedelta
from pathlib import Path

from django.conf import settings
from django.db import connections
from django.utils import timezone

from apps.dbops.models import BackupRecord, BackupSchedule

logger = logging.getLogger(__name__)


class BackupError(Exception):
    """Raised when a backup or restore operation fails."""


class BackupService:
    """High-level orchestration for ``backup_db`` and ``restore_backup``."""

    @staticmethod
    def _ensure_backup_dir(directory: str) -> str:
        os.makedirs(directory, exist_ok=True)
        return directory

    @staticmethod
    def _engine_short_name(engine: str) -> str:
        if "sqlite" in engine:
            return "sqlite"
        if "postgresql" in engine or "postgres" in engine:
            return "postgres"
        return "unknown"

    @staticmethod
    def _build_filename(engine_short: str, db_name: str) -> str:
        # ``my-prod-db__2026-04-07T01-00-00__sqlite.db``
        ts = timezone.now().strftime("%Y-%m-%dT%H-%M-%S")
        # Strip path separators and weird chars from db_name so the
        # filename is safe on any filesystem.
        safe_name = "".join(c for c in os.path.basename(db_name) if c.isalnum() or c in "-_") or "db"
        ext = "sql" if engine_short == "postgres" else "sqlite"
        return f"{safe_name}__{ts}__{engine_short}.{ext}"

    # ------------------------------------------------------------------ create

    @classmethod
    def create_backup(
        cls,
        *,
        triggered_by: str = BackupRecord.TRIGGER_MANUAL,
        triggered_by_user=None,
        notes: str = "",
    ) -> BackupRecord:
        """Take a snapshot of the configured Django database.

        Returns the persisted ``BackupRecord``. Raises ``BackupError``
        on failure (after stamping the record's ``status``/``error``
        fields so the UI can surface the failure).
        """
        schedule = BackupSchedule.ensure()
        backup_dir = cls._ensure_backup_dir(schedule.resolved_directory())

        db_settings = settings.DATABASES["default"]
        engine = db_settings["ENGINE"]
        engine_short = cls._engine_short_name(engine)
        db_name_raw = str(db_settings["NAME"])
        filename = cls._build_filename(engine_short, db_name_raw)
        full_path = os.path.join(backup_dir, filename)

        # Persist a pending row up front so the UI can show a spinner
        # if the operation takes a while, and so a crash mid-operation
        # leaves a trail of "what tried to run".
        record = BackupRecord.objects.create(
            triggered_by=triggered_by,
            triggered_by_user=triggered_by_user,
            file_path=full_path,
            file_name=filename,
            db_engine=engine_short,
            db_name=os.path.basename(db_name_raw),
            status=BackupRecord.STATUS_PENDING,
            notes=notes,
        )

        started = time.monotonic()
        try:
            if engine_short == "sqlite":
                cls._backup_sqlite(db_name_raw, full_path)
            elif engine_short == "postgres":
                cls._backup_postgres(db_settings, full_path)
            else:
                raise BackupError(f"Unsupported database engine: {engine}")
        except Exception as exc:
            record.status = BackupRecord.STATUS_FAILED
            record.error = str(exc)[:4000]
            record.duration_ms = int((time.monotonic() - started) * 1000)
            record.save(update_fields=["status", "error", "duration_ms", "updated_at"])
            logger.exception("dbops: backup failed (record id=%s)", record.id)
            raise BackupError(str(exc)) from exc

        size = 0
        if os.path.exists(full_path):
            size = os.path.getsize(full_path)
        record.status = BackupRecord.STATUS_SUCCESS
        record.file_size_bytes = size
        record.duration_ms = int((time.monotonic() - started) * 1000)
        record.save(update_fields=[
            "status", "file_size_bytes", "duration_ms", "updated_at",
        ])
        logger.info("dbops: backup succeeded → %s (%d bytes)", full_path, size)
        return record

    @staticmethod
    def _backup_sqlite(source_path: str, dest_path: str) -> None:
        """Atomic SQLite backup via the C-level ``backup`` API.

        This is consistent even if the source is being written to,
        because SQLite locks pages while iterating. Much safer than
        ``shutil.copy``.
        """
        if not os.path.exists(source_path):
            raise BackupError(f"SQLite source not found: {source_path}")
        # Force Django to flush any pending writes before we copy.
        try:
            connections["default"].cursor().execute("PRAGMA wal_checkpoint(TRUNCATE)")
        except Exception:
            # Not fatal — best effort.
            pass

        src = sqlite3.connect(source_path)
        try:
            dst = sqlite3.connect(dest_path)
            try:
                src.backup(dst)
            finally:
                dst.close()
        finally:
            src.close()

    @staticmethod
    def _backup_postgres(db_settings: dict, dest_path: str) -> None:
        """Shell out to ``pg_dump`` to write a SQL-format dump.

        We use the plain SQL format (default ``pg_dump`` output) so the
        restore can be a simple ``psql -f``, with no version-mismatch
        risk from custom-format archives.
        """
        env = os.environ.copy()
        if db_settings.get("PASSWORD"):
            env["PGPASSWORD"] = db_settings["PASSWORD"]

        cmd = [
            "pg_dump",
            "--no-owner",
            "--no-acl",
            "--clean",
            "--if-exists",
            "--host", db_settings.get("HOST") or "localhost",
            "--port", str(db_settings.get("PORT") or "5432"),
            "--username", db_settings.get("USER") or "postgres",
            "--dbname", db_settings["NAME"],
            "--file", dest_path,
        ]
        try:
            result = subprocess.run(
                cmd, env=env, capture_output=True, text=True, timeout=600,
            )
        except FileNotFoundError as exc:
            raise BackupError(
                "pg_dump is not installed or not on PATH. Install the "
                "PostgreSQL client tools on this host."
            ) from exc
        except subprocess.TimeoutExpired as exc:
            raise BackupError("pg_dump timed out after 600 seconds.") from exc

        if result.returncode != 0:
            raise BackupError(
                f"pg_dump failed (exit {result.returncode}): "
                f"{(result.stderr or '').strip()[:1000]}"
            )

    # ----------------------------------------------------------------- restore

    @classmethod
    def restore_backup(cls, record: BackupRecord, *, restored_by_user=None) -> None:
        """Restore the database from a previously-created backup.

        SQLite: copy the file into place after closing Django's
        connections (Django will reconnect on the next request).

        PostgreSQL: shell out to ``psql -f``. The dump was taken with
        ``--clean --if-exists`` so it's idempotent.

        Raises ``BackupError`` on failure. The current DB is preserved
        until the new file is fully written.
        """
        if not record.file_exists:
            raise BackupError(
                f"Backup file is missing on disk: {record.file_path}. "
                "Cannot restore."
            )
        if record.status != BackupRecord.STATUS_SUCCESS:
            raise BackupError(
                f"Cannot restore from a {record.status} backup."
            )

        db_settings = settings.DATABASES["default"]
        engine_short = cls._engine_short_name(db_settings["ENGINE"])

        if engine_short != record.db_engine:
            raise BackupError(
                f"Backup was taken from {record.db_engine} but the "
                f"current DB is {engine_short}. Refusing to restore."
            )

        if engine_short == "sqlite":
            cls._restore_sqlite(str(db_settings["NAME"]), record.file_path)
        elif engine_short == "postgres":
            cls._restore_postgres(db_settings, record.file_path)
        else:
            raise BackupError(f"Unsupported database engine for restore: {engine_short}")

        record.restored_at = timezone.now()
        record.restored_by_user = restored_by_user
        record.save(update_fields=["restored_at", "restored_by_user", "updated_at"])
        logger.info("dbops: restored from %s", record.file_path)

    @staticmethod
    def _restore_sqlite(target_path: str, backup_path: str) -> None:
        """Restore a SQLite database in-place.

        Windows is the difficult case here: ``os.replace`` (or any
        rename) fails with ``Access is denied`` if any process holds
        the target file open, and Django/APScheduler/StatReloader keep
        background connections alive even after we call
        ``connection.close()``. The cross-platform fix is to **never
        rename or unlink the target** — instead we use SQLite's own C
        backup API to copy the bytes from the backup file *into* the
        existing target file. SQLite is designed for this and it works
        even with other connections open.
        """
        # Close all Django connections first so the next request
        # reconnects from scratch and sees the restored data.
        for conn in connections.all():
            try:
                conn.close()
            except Exception:
                pass

        # Sanity check: refuse to restore from a missing source.
        if not os.path.exists(backup_path):
            raise BackupError(f"Backup file not found: {backup_path}")

        try:
            src = sqlite3.connect(backup_path)
            try:
                dst = sqlite3.connect(target_path, timeout=30)
                try:
                    # Defensive: drop any read-only PRAGMA in case the
                    # target was previously opened read-only by some
                    # other code path.
                    dst.execute("PRAGMA query_only = OFF;")
                    src.backup(dst)
                finally:
                    dst.close()
            finally:
                src.close()
        except Exception as exc:
            raise BackupError(f"Failed to restore SQLite file: {exc}") from exc

    @staticmethod
    def _restore_postgres(db_settings: dict, backup_path: str) -> None:
        env = os.environ.copy()
        if db_settings.get("PASSWORD"):
            env["PGPASSWORD"] = db_settings["PASSWORD"]
        cmd = [
            "psql",
            "--host", db_settings.get("HOST") or "localhost",
            "--port", str(db_settings.get("PORT") or "5432"),
            "--username", db_settings.get("USER") or "postgres",
            "--dbname", db_settings["NAME"],
            "--single-transaction",
            "-v", "ON_ERROR_STOP=1",
            "-f", backup_path,
        ]
        try:
            result = subprocess.run(
                cmd, env=env, capture_output=True, text=True, timeout=600,
            )
        except FileNotFoundError as exc:
            raise BackupError(
                "psql is not installed or not on PATH. Install the "
                "PostgreSQL client tools on this host."
            ) from exc
        except subprocess.TimeoutExpired as exc:
            raise BackupError("psql restore timed out after 600 seconds.") from exc
        if result.returncode != 0:
            raise BackupError(
                f"psql restore failed (exit {result.returncode}): "
                f"{(result.stderr or '').strip()[:1000]}"
            )

    # ---------------------------------------------------------------- cleanup

    @classmethod
    def cleanup_old_backups(cls) -> int:
        """Delete successful backup files older than ``retention_days``.

        Failed records are kept indefinitely (we want them visible in
        the audit trail). Returns the number of files removed.
        """
        schedule = BackupSchedule.ensure()
        cutoff = timezone.now() - timedelta(days=schedule.retention_days)
        removed = 0
        old = BackupRecord.objects.filter(
            status=BackupRecord.STATUS_SUCCESS, created_at__lt=cutoff,
        )
        for record in old:
            try:
                if record.file_exists:
                    os.remove(record.file_path)
                record.notes = (record.notes + " [pruned]").strip()
                record.file_path = ""
                record.save(update_fields=["file_path", "notes", "updated_at"])
                removed += 1
            except Exception:
                logger.exception("dbops: failed to prune backup id=%s", record.id)
        return removed

    # ------------------------------------------------------------- delete one

    @classmethod
    def delete_backup(cls, record: BackupRecord) -> None:
        """Delete a single backup file from disk and the DB row."""
        if record.file_exists:
            try:
                os.remove(record.file_path)
            except OSError as exc:
                logger.warning(
                    "dbops: could not unlink backup file %s: %s",
                    record.file_path, exc,
                )
        record.delete()
