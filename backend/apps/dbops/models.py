"""Models for database backups and the daily-backup scheduler.

Two tables:

* ``BackupSchedule`` — singleton (always exactly one row, id=1) holding
  the cron-like time at which the daily backup should run, the
  retention window, and an enabled flag. Admins update this from the
  UI; the in-process scheduler re-reads it on every tick.

* ``BackupRecord`` — one row per backup attempt (success or failure).
  Stores the file path on disk, file size, the user who triggered it
  (NULL for scheduled runs), the engine the backup was taken from
  (sqlite/postgres), and any error message.
"""
from __future__ import annotations

import os

from django.conf import settings
from django.db import models

from apps.core.models import BaseModel


class BackupSchedule(BaseModel):
    """Singleton row holding the daily backup schedule.

    There is exactly one row in this table at all times. ``ensure()``
    creates it on first read with safe defaults so admins never see an
    empty UI.
    """

    SINGLETON_ID = 1

    enabled = models.BooleanField(default=True)
    # Time of day (in the user's local timezone — IST per app config).
    # Stored as two integers because django-apscheduler's CronTrigger
    # accepts ``hour=...`` / ``minute=...`` natively, and storing them
    # as plain ints is easier to surface in the admin UI than a
    # ``cron_expression`` string.
    hour = models.PositiveSmallIntegerField(default=1)
    minute = models.PositiveSmallIntegerField(default=0)
    # How many days of backups to keep. Older successful backups are
    # pruned by the cleanup pass at the end of each scheduled run.
    retention_days = models.PositiveSmallIntegerField(default=30)
    # Where on disk backups go. Defaults to BACKUP_DIR from settings,
    # but admins can override per environment.
    backup_directory = models.CharField(max_length=512, blank=True, default="")
    last_run_at = models.DateTimeField(null=True, blank=True)
    last_run_status = models.CharField(max_length=32, blank=True, default="")
    last_run_error = models.TextField(blank=True, default="")

    class Meta:
        db_table = "dbops_backup_schedule"
        verbose_name = "Backup schedule"
        verbose_name_plural = "Backup schedule"

    def __str__(self) -> str:
        return (
            f"BackupSchedule(enabled={self.enabled}, "
            f"{self.hour:02d}:{self.minute:02d} {settings.TIME_ZONE})"
        )

    @classmethod
    def ensure(cls) -> "BackupSchedule":
        """Return the singleton, creating it on first call."""
        obj, _ = cls.objects.get_or_create(
            id=cls.SINGLETON_ID,
            defaults={"enabled": True, "hour": 1, "minute": 0, "retention_days": 30},
        )
        return obj

    def resolved_directory(self) -> str:
        """Return the directory backups should be written to.

        Falls back to ``settings.BACKUP_DIR`` when the admin hasn't
        overridden it. The directory is created on demand by the
        backup service.
        """
        return self.backup_directory or getattr(
            settings, "BACKUP_DIR", os.path.join(settings.BASE_DIR, "backups"),
        )


class BackupRecord(BaseModel):
    """One row per backup attempt — successful or failed."""

    STATUS_PENDING = "pending"
    STATUS_SUCCESS = "success"
    STATUS_FAILED = "failed"
    STATUS_CHOICES = [
        (STATUS_PENDING, "Pending"),
        (STATUS_SUCCESS, "Success"),
        (STATUS_FAILED, "Failed"),
    ]

    TRIGGER_MANUAL = "manual"
    TRIGGER_SCHEDULED = "scheduled"
    TRIGGER_CHOICES = [
        (TRIGGER_MANUAL, "Manual"),
        (TRIGGER_SCHEDULED, "Scheduled"),
    ]

    triggered_by = models.CharField(
        max_length=16, choices=TRIGGER_CHOICES, default=TRIGGER_MANUAL,
    )
    triggered_by_user = models.ForeignKey(
        "users.User",
        null=True, blank=True,
        on_delete=models.SET_NULL,
        related_name="triggered_backups",
    )
    file_path = models.CharField(max_length=1024, blank=True, default="")
    file_name = models.CharField(max_length=256, blank=True, default="")
    file_size_bytes = models.BigIntegerField(default=0)
    db_engine = models.CharField(max_length=32, blank=True, default="")
    db_name = models.CharField(max_length=255, blank=True, default="")
    status = models.CharField(
        max_length=16, choices=STATUS_CHOICES, default=STATUS_PENDING, db_index=True,
    )
    error = models.TextField(blank=True, default="")
    notes = models.CharField(max_length=512, blank=True, default="")
    duration_ms = models.PositiveIntegerField(default=0)

    # Restore tracking — when an admin restores from this backup, we
    # stamp these so the UI can surface "Last restored on …".
    restored_at = models.DateTimeField(null=True, blank=True)
    restored_by_user = models.ForeignKey(
        "users.User",
        null=True, blank=True,
        on_delete=models.SET_NULL,
        related_name="restored_backups",
    )

    class Meta:
        db_table = "dbops_backup_records"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["status", "-created_at"]),
        ]

    def __str__(self) -> str:
        return f"BackupRecord({self.file_name or self.id}, {self.status})"

    @property
    def file_exists(self) -> bool:
        return bool(self.file_path) and os.path.exists(self.file_path)
