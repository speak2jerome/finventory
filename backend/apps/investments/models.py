"""Investment and savings instrument models."""
from decimal import Decimal

from django.conf import settings
from django.db import models

from apps.core.enums import InvestmentType
from apps.core.models import BaseModel, SoftDeleteModel


class InvestmentHolding(SoftDeleteModel):
    """A user's investment or savings instrument."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="investment_holdings",
        db_index=True,
    )
    account = models.ForeignKey(
        "accounts.Account",
        on_delete=models.PROTECT,
        related_name="investment_holdings",
    )
    name = models.CharField(max_length=200)
    investment_type = models.CharField(
        max_length=25, choices=InvestmentType.choices,
    )
    provider = models.CharField(max_length=200, blank=True, default="")
    principal_amount = models.DecimalField(
        max_digits=15, decimal_places=2, default=Decimal("0.00"),
    )
    current_value = models.DecimalField(
        max_digits=15, decimal_places=2, default=Decimal("0.00"),
    )
    expected_return_rate = models.DecimalField(
        max_digits=5, decimal_places=2, default=Decimal("0.00"),
    )
    currency = models.CharField(max_length=3, default="INR")
    start_date = models.DateField(null=True, blank=True)
    end_date = models.DateField(null=True, blank=True)
    is_active = models.BooleanField(default=True)
    notes = models.TextField(blank=True, default="")
    closure_reason = models.CharField(max_length=30, null=True, blank=True)
    closed_at = models.DateTimeField(null=True, blank=True)
    closure_notes = models.TextField(blank=True, default="")

    # For recurring instruments (SIP, RD)
    is_recurring = models.BooleanField(default=False)
    recurring_amount = models.DecimalField(
        max_digits=15, decimal_places=2, null=True, blank=True,
    )
    recurring_day = models.PositiveSmallIntegerField(null=True, blank=True)

    # Instrument-specific fields stored as JSON for flexibility
    metadata = models.JSONField(default=dict, blank=True)

    class Meta:
        db_table = "investment_holdings"
        indexes = [
            models.Index(fields=["user", "investment_type"]),
            models.Index(fields=["user", "is_active"]),
        ]

    def __str__(self):
        return f"{self.name} ({self.investment_type})"


class InvestmentTransaction(BaseModel):
    """Buy/sell/dividend events for a holding."""

    ACTION_CHOICES = [
        ("buy", "Buy"),
        ("sell", "Sell"),
        ("dividend", "Dividend"),
    ]

    holding = models.ForeignKey(
        InvestmentHolding,
        on_delete=models.CASCADE,
        related_name="investment_transactions",
    )
    action = models.CharField(max_length=10, choices=ACTION_CHOICES)
    amount = models.DecimalField(max_digits=15, decimal_places=2)
    units = models.DecimalField(
        max_digits=15, decimal_places=6, null=True, blank=True,
    )
    price_per_unit = models.DecimalField(
        max_digits=15, decimal_places=2, null=True, blank=True,
    )
    date = models.DateField()
    ledger_transaction = models.OneToOneField(
        "ledger.Transaction",
        on_delete=models.SET_NULL,
        null=True, blank=True,
        related_name="investment_detail",
    )
    fees = models.DecimalField(
        max_digits=10, decimal_places=2, default=Decimal("0.00"),
    )
    notes = models.CharField(max_length=500, blank=True, default="")

    class Meta:
        db_table = "investment_transactions"
        indexes = [
            models.Index(fields=["holding", "date"]),
        ]

    def __str__(self):
        return f"{self.action} {self.amount} on {self.date}"
