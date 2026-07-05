"""Central ledger models — the heart of the financial system."""
from decimal import Decimal

from django.conf import settings
from django.db import models

from apps.core.enums import TransactionStatus, TransactionType
from apps.core.models import SoftDeleteModel
from apps.core.validators import validate_positive_amount


class Transaction(SoftDeleteModel):
    """Every financial event in the system creates a Transaction here."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="transactions",
        db_index=True,
    )
    transaction_type = models.CharField(
        max_length=25,
        choices=TransactionType.choices,
        db_index=True,
    )
    status = models.CharField(
        max_length=15,
        choices=TransactionStatus.choices,
        default=TransactionStatus.POSTED,
        db_index=True,
    )
    amount = models.DecimalField(
        max_digits=15,
        decimal_places=2,
        validators=[validate_positive_amount],
    )
    currency = models.CharField(max_length=3, default="INR")
    date = models.DateField(db_index=True)
    description = models.CharField(max_length=500)
    notes = models.TextField(blank=True, default="")

    # Account links
    account = models.ForeignKey(
        "accounts.Account",
        on_delete=models.PROTECT,
        related_name="transactions",
        db_index=True,
    )
    to_account = models.ForeignKey(
        "accounts.Account",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="incoming_transfers",
    )

    category = models.ForeignKey(
        "categories.Category",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="transactions",
    )

    # Cross-entity origin tracking
    recurring_instance = models.ForeignKey(
        "recurring.RecurringInstance",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="transactions",
    )
    investment_holding = models.ForeignKey(
        "investments.InvestmentHolding",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="transactions",
    )
    liability = models.ForeignKey(
        "liabilities.Liability",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="transactions",
    )

    reference_number = models.CharField(max_length=100, blank=True, default="")

    class Meta:
        db_table = "transactions"
        indexes = [
            models.Index(fields=["user", "date"]),
            models.Index(fields=["user", "transaction_type"]),
            models.Index(fields=["user", "status"]),
            models.Index(fields=["user", "account", "date"]),
            models.Index(fields=["user", "category", "date"]),
        ]
        constraints = [
            models.CheckConstraint(
                check=models.Q(amount__gt=0),
                name="transaction_amount_positive",
            ),
        ]

    def __str__(self):
        return f"{self.transaction_type} {self.amount} on {self.date}"
