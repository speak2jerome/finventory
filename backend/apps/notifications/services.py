"""Notification services."""
from django.utils import timezone

from apps.notifications.models import Notification


class NotificationService:
    @staticmethod
    def create_notification(user, notification_type, title, message, **kwargs):
        return Notification.objects.create(
            user=user,
            notification_type=notification_type,
            title=title,
            message=message,
            **kwargs,
        )

    @staticmethod
    def mark_read(notification):
        notification.is_read = True
        notification.read_at = timezone.now()
        notification.save(update_fields=["is_read", "read_at", "updated_at"])

    @staticmethod
    def mark_all_read(user) -> int:
        return Notification.objects.filter(
            user=user, is_read=False,
        ).update(is_read=True, read_at=timezone.now())

    @staticmethod
    def get_unread_count(user) -> int:
        return Notification.objects.filter(user=user, is_read=False).count()
