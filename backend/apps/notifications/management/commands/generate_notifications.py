"""Management command to generate automated notifications."""
from django.core.management.base import BaseCommand

from apps.notifications.generators import generate_upcoming_recurring_notifications


class Command(BaseCommand):
    help = "Generate notifications for upcoming recurring payments and other alerts."

    def handle(self, *args, **options):
        count = generate_upcoming_recurring_notifications()
        self.stdout.write(
            self.style.SUCCESS(f"Generated {count} recurring-due notification(s).")
        )
