"""``manage.py backup_db`` — runs a one-shot backup.

Useful both for ad-hoc admin runs ("``manage.py backup_db --notes \"before
migration X\"``") and as the entry point invoked by system cron when an
operator prefers to drive the schedule from outside Django.

Exits 0 on success, 1 on failure (matching standard Unix conventions
so cron / Task Scheduler can detect failures).
"""
from __future__ import annotations

import sys
from typing import Any

from django.core.management.base import BaseCommand

from apps.dbops.models import BackupRecord
from apps.dbops.services import BackupError, BackupService


class Command(BaseCommand):
    help = "Take a one-shot backup of the configured Django database."

    def add_arguments(self, parser: Any) -> None:
        parser.add_argument(
            "--notes",
            default="",
            help="Optional free-text notes attached to the backup record.",
        )
        parser.add_argument(
            "--triggered-by",
            choices=[BackupRecord.TRIGGER_MANUAL, BackupRecord.TRIGGER_SCHEDULED],
            default=BackupRecord.TRIGGER_MANUAL,
            help="How this run was triggered (used for the audit trail).",
        )

    def handle(self, *args: Any, **options: Any) -> None:
        notes = options["notes"]
        triggered_by = options["triggered_by"]

        self.stdout.write(self.style.MIGRATE_HEADING("Starting backup..."))
        try:
            record = BackupService.create_backup(
                triggered_by=triggered_by, notes=notes,
            )
        except BackupError as exc:
            self.stderr.write(self.style.ERROR(f"Backup failed: {exc}"))
            sys.exit(1)

        self.stdout.write(
            self.style.SUCCESS(
                f"OK  {record.file_name}  ({record.file_size_bytes:,} bytes, "
                f"{record.duration_ms} ms)"
            )
        )

        try:
            removed = BackupService.cleanup_old_backups()
            if removed:
                self.stdout.write(f"Pruned {removed} old backup(s).")
        except Exception as exc:
            # Cleanup failure shouldn't fail the backup itself.
            self.stderr.write(self.style.WARNING(f"Cleanup warning: {exc}"))
