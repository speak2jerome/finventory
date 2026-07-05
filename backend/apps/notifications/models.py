"""Notification models."""
from django.conf import settings
from django.db import models

from apps.core.enums import NotificationType
from apps.core.models import BaseModel


class Notification(BaseModel):
    """User notification or alert."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="notifications",
        db_index=True,
    )
    notification_type = models.CharField(
        max_length=20, choices=NotificationType.choices,
    )
    title = models.CharField(max_length=200)
    message = models.TextField()
    is_read = models.BooleanField(default=False, db_index=True)
    read_at = models.DateTimeField(null=True, blank=True)
    action_url = models.CharField(max_length=500, blank=True, default="")
    related_object_type = models.CharField(max_length=50, blank=True, default="")
    related_object_id = models.UUIDField(null=True, blank=True)

    class Meta:
        db_table = "notifications"
        indexes = [
            models.Index(fields=["user", "is_read", "-created_at"]),
        ]
        ordering = ["-created_at"]

    def __str__(self):
        return self.title
