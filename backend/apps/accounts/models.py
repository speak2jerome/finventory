"""Financial account models."""
from decimal import Decimal

from django.conf import settings
from django.db import models

from apps.core.enums import AccountType
from apps.core.models import SoftDeleteModel


class Account(SoftDeleteModel):
    """A user's financial account (bank, wallet, credit card, etc.)."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="accounts",
        db_index=True,
    )
    name = models.CharField(max_length=150)
    account_type = models.CharField(
        max_length=20,
        choices=AccountType.choices,
        db_index=True,
    )
    currency = models.CharField(max_length=3, default="INR")
    balance = models.DecimalField(
        max_digits=15, decimal_places=2, default=Decimal("0.00"),
    )
    initial_balance = models.DecimalField(
        max_digits=15, decimal_places=2, default=Decimal("0.00"),
    )
    institution_name = models.CharField(max_length=200, blank=True, default="")
    account_number_last4 = models.CharField(max_length=4, blank=True, default="")
    is_active = models.BooleanField(default=True)
    notes = models.TextField(blank=True, default="")

    class Meta:
        db_table = "accounts"
        constraints = [
            models.UniqueConstraint(
                fields=["user", "name"],
                condition=models.Q(is_deleted=False),
                name="unique_active_account_name_per_user",
            )
        ]
        indexes = [
            models.Index(fields=["user", "account_type"]),
            models.Index(fields=["user", "is_active"]),
        ]

    def __str__(self):
        return f"{self.name} ({self.account_type})"
