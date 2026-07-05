"""``manage.py restore_backup --id <uuid>`` — restore from a backup.

Intentionally **destructive** — this overwrites the live database with
the contents of a backup file. The command refuses to run unless the
caller passes ``--yes-i-really-mean-it`` so that nobody can fat-finger
a production restore from inside an SSH session.
"""
from __future__ import annotations

import sys
from typing import Any

from django.core.management.base import BaseCommand, CommandError

from apps.dbops.models import BackupRecord
from apps.dbops.services import BackupError, BackupService


class Command(BaseCommand):
    help = "Restore the configured Django database from a previously-created backup."

    def add_arguments(self, parser: Any) -> None:
        parser.add_argument(
            "--id",
            required=True,
            help="UUID of the BackupRecord to restore from.",
        )
        parser.add_argument(
            "--yes-i-really-mean-it",
            action="store_true",
            help=(
                "Required confirmation flag. Without it the command refuses to "
                "run, since restoring is destructive."
            ),
        )

    def handle(self, *args: Any, **options: Any) -> None:
        if not options["yes_i_really_mean_it"]:
            raise CommandError(
                "Refusing to restore: pass --yes-i-really-mean-it to confirm."
            )

        try:
            record = BackupRecord.objects.get(pk=options["id"])
        except BackupRecord.DoesNotExist:
            raise CommandError(f"No BackupRecord with id={options['id']}")

        self.stdout.write(
            self.style.WARNING(
                f"Restoring from {record.file_name} ({record.db_engine}, "
                f"{record.file_size_bytes:,} bytes)..."
            )
        )
        try:
            BackupService.restore_backup(record)
        except BackupError as exc:
            self.stderr.write(self.style.ERROR(f"Restore failed: {exc}"))
            sys.exit(1)
        self.stdout.write(self.style.SUCCESS("Restore completed."))
