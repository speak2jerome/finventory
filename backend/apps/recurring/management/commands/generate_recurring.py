"""Management command to generate recurring instances."""
from datetime import date, timedelta

from django.core.management.base import BaseCommand

from apps.recurring.services import RecurringService


class Command(BaseCommand):
    help = "Generate recurring instances for upcoming dates."

    def add_arguments(self, parser):
        parser.add_argument(
            "--days-ahead",
            type=int,
            default=7,
            help="Generate instances up to N days ahead (default: 7).",
        )

    def handle(self, *args, **options):
        days_ahead = options["days_ahead"]
        up_to = date.today() + timedelta(days=days_ahead)
        count = RecurringService.generate_instances(up_to_date=up_to)
        self.stdout.write(
            self.style.SUCCESS(f"Generated {count} recurring instances up to {up_to}.")
        )
