"""Category models."""
from django.conf import settings
from django.db import models

from apps.core.enums import CategoryType
from apps.core.models import SoftDeleteModel


class Category(SoftDeleteModel):
    """Income or expense category. Can be system-default or user-custom."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="categories",
        null=True,
        blank=True,
        db_index=True,
    )
    name = models.CharField(max_length=100)
    category_type = models.CharField(
        max_length=10,
        choices=CategoryType.choices,
        db_index=True,
    )
    parent = models.ForeignKey(
        "self",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="children",
    )
    icon = models.CharField(max_length=50, blank=True, default="")
    color = models.CharField(max_length=7, blank=True, default="#6B7280")
    is_system = models.BooleanField(default=False)
    sort_order = models.PositiveIntegerField(default=0)

    class Meta:
        db_table = "categories"
        constraints = [
            models.UniqueConstraint(
                fields=["user", "name", "category_type"],
                condition=models.Q(is_deleted=False),
                name="unique_active_category_per_user",
            )
        ]
        indexes = [
            models.Index(fields=["user", "category_type"]),
        ]
        ordering = ["sort_order", "name"]

    def __str__(self):
        return f"{self.name} ({self.category_type})"
