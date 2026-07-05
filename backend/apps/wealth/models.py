"""Wealth and net worth snapshot models."""
from django.conf import settings
from django.db import models

from apps.core.models import BaseModel


class NetWorthSnapshot(BaseModel):
    """Point-in-time snapshot of a user's net worth."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="net_worth_snapshots",
        db_index=True,
    )
    date = models.DateField(db_index=True)
    total_assets = models.DecimalField(max_digits=15, decimal_places=2)
    total_liabilities = models.DecimalField(max_digits=15, decimal_places=2)
    net_worth = models.DecimalField(max_digits=15, decimal_places=2)
    asset_breakdown = models.JSONField(default=dict)
    liability_breakdown = models.JSONField(default=dict)

    class Meta:
        db_table = "net_worth_snapshots"
        constraints = [
            models.UniqueConstraint(
                fields=["user", "date"],
                name="unique_snapshot_per_user_date",
            )
        ]
        indexes = [
            models.Index(fields=["user", "date"]),
        ]

    def __str__(self):
        return f"Net worth {self.net_worth} on {self.date}"
