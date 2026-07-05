"""Notification generators for automated alerts."""
from datetime import date, timedelta

from apps.notifications.models import Notification
from apps.recurring.models import RecurringInstance


def generate_upcoming_recurring_notifications():
    """Create notifications for recurring instances due in 3 days."""
    target_date = date.today() + timedelta(days=3)
    instances = RecurringInstance.objects.filter(
        scheduled_date=target_date,
        status="pending_approval",
    ).select_related("rule", "rule__user")

    created = 0
    for inst in instances:
        # Check if notification already exists for this instance
        exists = Notification.objects.filter(
            user=inst.rule.user,
            notification_type="recurring_due",
            related_object_type="recurring_instance",
            related_object_id=inst.id,
        ).exists()
        if not exists:
            Notification.objects.create(
                user=inst.rule.user,
                title=f"Upcoming: {inst.rule.name}",
                message=(
                    f"{inst.rule.name} of \u20b9{inst.amount} is due on "
                    f"{inst.scheduled_date.strftime('%d %b %Y')}"
                ),
                notification_type="recurring_due",
                related_object_type="recurring_instance",
                related_object_id=inst.id,
                action_url=f"/approvals",
            )
            created += 1
    return created
