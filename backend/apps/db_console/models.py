"""Models for the read-only DB query console.

Three tables:

* ``DBConsoleAccessOTP`` — short-lived 6-digit codes (10 min, hashed)
  emailed to the admin to prove they still control the inbox before
  they're allowed to enter the console. Same shape as the
  ``EmailVerificationOTP`` and ``PasswordChangeOTP`` we already use.

* ``DBConsoleAccessSession`` — once an OTP is verified, a 64-char
  random ``client_token`` is issued and stored. The token is what the
  frontend sends with every query request. Sessions automatically
  expire 2 hours after issuance, can be revoked early (on tab close /
  route change), and are bound to one user.

* ``DBConsoleQuery`` — append-only history of executed (or attempted)
  queries, scoped per user. The latest 100 are kept and older rows are
  trimmed on insert. We deliberately store the *SQL text* and the
  *row count* but **never** the actual rows.
"""
from __future__ import annotations

import hashlib
import secrets
from datetime import timedelta

from django.db import models
from django.utils import timezone

from apps.core.models import BaseModel


class DBConsoleAccessOTP(BaseModel):
    """6-digit OTP that grants access to the DB console after verification."""

    OTP_TTL_MINUTES = 10
    MAX_ATTEMPTS = 3
    LOCKOUT_MINUTES = 30

    user = models.ForeignKey(
        "users.User", on_delete=models.CASCADE, related_name="db_console_otps",
    )
    otp_hash = models.CharField(max_length=64)  # sha256 hex
    expires_at = models.DateTimeField(db_index=True)
    attempts = models.PositiveSmallIntegerField(default=0)
    locked_until = models.DateTimeField(null=True, blank=True, db_index=True)
    used_at = models.DateTimeField(null=True, blank=True)
    requested_ip = models.GenericIPAddressField(null=True, blank=True)

    class Meta:
        db_table = "db_console_access_otps"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["user", "used_at"]),
        ]

    def __str__(self) -> str:
        return f"DBConsoleAccessOTP(user={self.user_id}, used={self.used_at is not None})"

    @staticmethod
    def hash_otp(otp: str) -> str:
        return hashlib.sha256(otp.encode("utf-8")).hexdigest()

    @classmethod
    def generate_code(cls) -> str:
        return f"{secrets.randbelow(1_000_000):06d}"

    @classmethod
    def get_active_lockout(cls, user) -> "DBConsoleAccessOTP | None":
        return (
            cls.objects.filter(
                user=user,
                locked_until__isnull=False,
                locked_until__gt=timezone.now(),
            )
            .order_by("-locked_until")
            .first()
        )

    @classmethod
    def issue(cls, *, user, requested_ip: str | None = None) -> tuple["DBConsoleAccessOTP", str]:
        code = cls.generate_code()
        record = cls.objects.create(
            user=user,
            otp_hash=cls.hash_otp(code),
            expires_at=timezone.now() + timedelta(minutes=cls.OTP_TTL_MINUTES),
            requested_ip=requested_ip,
        )
        return record, code

    def is_locked(self) -> bool:
        return self.locked_until is not None and self.locked_until > timezone.now()

    def is_valid(self) -> bool:
        return (
            self.used_at is None
            and not self.is_locked()
            and self.expires_at > timezone.now()
            and self.attempts < self.MAX_ATTEMPTS
        )

    def register_attempt(self) -> None:
        self.attempts = (self.attempts or 0) + 1
        update_fields = ["attempts", "updated_at"]
        if self.attempts >= self.MAX_ATTEMPTS:
            self.locked_until = timezone.now() + timedelta(minutes=self.LOCKOUT_MINUTES)
            update_fields.append("locked_until")
        self.save(update_fields=update_fields)

    def mark_used(self) -> None:
        self.used_at = timezone.now()
        self.save(update_fields=["used_at", "updated_at"])


class DBConsoleAccessSession(BaseModel):
    """Active 2-hour access window. Frontend sends ``client_token`` with each query."""

    SESSION_TTL_HOURS = 2

    user = models.ForeignKey(
        "users.User", on_delete=models.CASCADE, related_name="db_console_sessions",
    )
    client_token = models.CharField(max_length=128, unique=True, db_index=True)
    granted_at = models.DateTimeField(default=timezone.now)
    expires_at = models.DateTimeField(db_index=True)
    last_seen_at = models.DateTimeField(default=timezone.now)
    revoked_at = models.DateTimeField(null=True, blank=True)
    granted_ip = models.GenericIPAddressField(null=True, blank=True)

    class Meta:
        db_table = "db_console_access_sessions"
        ordering = ["-granted_at"]
        indexes = [
            models.Index(fields=["user", "revoked_at", "expires_at"]),
        ]

    def __str__(self) -> str:
        return f"DBConsoleAccessSession(user={self.user_id}, valid={self.is_valid()})"

    @classmethod
    def issue(cls, *, user, granted_ip: str | None = None) -> "DBConsoleAccessSession":
        # Revoke any existing active sessions for this user — only one
        # active console at a time per admin.
        cls.objects.filter(user=user, revoked_at__isnull=True).update(
            revoked_at=timezone.now(),
        )
        return cls.objects.create(
            user=user,
            client_token=secrets.token_urlsafe(64),
            granted_at=timezone.now(),
            expires_at=timezone.now() + timedelta(hours=cls.SESSION_TTL_HOURS),
            last_seen_at=timezone.now(),
            granted_ip=granted_ip,
        )

    def is_valid(self) -> bool:
        return (
            self.revoked_at is None
            and self.expires_at > timezone.now()
        )

    def touch(self) -> None:
        self.last_seen_at = timezone.now()
        self.save(update_fields=["last_seen_at", "updated_at"])

    def revoke(self) -> None:
        if self.revoked_at is None:
            self.revoked_at = timezone.now()
            self.save(update_fields=["revoked_at", "updated_at"])


class DBConsoleQuery(BaseModel):
    """Audit log of executed (or attempted) queries — last 100 per user."""

    HISTORY_LIMIT_PER_USER = 100

    STATUS_SUCCESS = "success"
    STATUS_ERROR = "error"
    STATUS_BLOCKED = "blocked"
    STATUS_CHOICES = [
        (STATUS_SUCCESS, "Success"),
        (STATUS_ERROR, "Error"),
        (STATUS_BLOCKED, "Blocked"),
    ]

    user = models.ForeignKey(
        "users.User", on_delete=models.CASCADE, related_name="db_console_queries",
    )
    sql = models.TextField()
    status = models.CharField(max_length=16, choices=STATUS_CHOICES, db_index=True)
    error = models.TextField(blank=True, default="")
    row_count = models.IntegerField(default=0)
    duration_ms = models.PositiveIntegerField(default=0)
    truncated = models.BooleanField(default=False)
    executed_at = models.DateTimeField(default=timezone.now, db_index=True)

    class Meta:
        db_table = "db_console_queries"
        ordering = ["-executed_at"]
        indexes = [
            models.Index(fields=["user", "-executed_at"]),
        ]

    def __str__(self) -> str:
        return f"DBConsoleQuery(user={self.user_id}, status={self.status})"

    @classmethod
    def record(
        cls,
        *,
        user,
        sql: str,
        status: str,
        error: str = "",
        row_count: int = 0,
        duration_ms: int = 0,
        truncated: bool = False,
    ) -> "DBConsoleQuery":
        """Insert a new history row and prune oldest rows beyond the
        per-user limit (FIFO eviction)."""
        row = cls.objects.create(
            user=user,
            sql=sql[:8000],  # cap text size — extreme queries get truncated
            status=status,
            error=error[:2000] if error else "",
            row_count=row_count,
            duration_ms=duration_ms,
            truncated=truncated,
        )
        # Prune oldest entries beyond the limit. We keep this fast by
        # only running it if the user has more than the cap.
        count = cls.objects.filter(user=user).count()
        if count > cls.HISTORY_LIMIT_PER_USER:
            stale_ids = list(
                cls.objects.filter(user=user)
                .order_by("-executed_at")
                .values_list("id", flat=True)[cls.HISTORY_LIMIT_PER_USER:]
            )
            if stale_ids:
                cls.objects.filter(id__in=stale_ids).delete()
        return row
