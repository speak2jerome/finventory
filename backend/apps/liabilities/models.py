"""Liability and loan models."""
from decimal import Decimal

from django.conf import settings
from django.db import models

from apps.core.enums import LiabilityType
from apps.core.models import BaseModel, SoftDeleteModel


class Liability(SoftDeleteModel):
    """A user's loan or debt obligation."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="liabilities",
        db_index=True,
    )
    name = models.CharField(max_length=200)
    liability_type = models.CharField(
        max_length=25, choices=LiabilityType.choices,
    )
    lender_name = models.CharField(max_length=200, blank=True, default="")
    original_amount = models.DecimalField(max_digits=15, decimal_places=2)
    current_balance = models.DecimalField(max_digits=15, decimal_places=2)
    interest_rate = models.DecimalField(
        max_digits=5, decimal_places=2, default=Decimal("0.00"),
    )
    tenure_months = models.PositiveIntegerField(null=True, blank=True)
    emi_amount = models.DecimalField(
        max_digits=15, decimal_places=2, null=True, blank=True,
    )
    start_date = models.DateField()
    end_date = models.DateField(null=True, blank=True)
    payment_account = models.ForeignKey(
        "accounts.Account",
        on_delete=models.SET_NULL,
        null=True, blank=True,
        related_name="liability_payments_from",
    )
    is_active = models.BooleanField(default=True)
    notes = models.TextField(blank=True, default="")
    closure_reason = models.CharField(max_length=30, null=True, blank=True)
    closed_at = models.DateTimeField(null=True, blank=True)
    closure_notes = models.TextField(blank=True, default="")

    # Instrument-specific fields stored as JSON for flexibility
    metadata = models.JSONField(default=dict, blank=True)

    parent_credit_card = models.ForeignKey(
        "self", on_delete=models.CASCADE,
        null=True, blank=True,
        related_name="cc_emis",
    )

    class Meta:
        db_table = "liabilities"
        indexes = [
            models.Index(fields=["user", "liability_type"]),
            models.Index(fields=["user", "is_active"]),
        ]

    def __str__(self):
        return f"{self.name} ({self.liability_type})"


class LiabilityPayment(BaseModel):
    """Individual payment against a liability."""

    liability = models.ForeignKey(
        Liability,
        on_delete=models.CASCADE,
        related_name="payments",
    )
    amount = models.DecimalField(max_digits=15, decimal_places=2)
    principal_amount = models.DecimalField(
        max_digits=15, decimal_places=2, default=Decimal("0.00"),
    )
    interest_amount = models.DecimalField(
        max_digits=15, decimal_places=2, default=Decimal("0.00"),
    )
    date = models.DateField()
    ledger_transaction = models.OneToOneField(
        "ledger.Transaction",
        on_delete=models.SET_NULL,
        null=True, blank=True,
        related_name="liability_payment_detail",
    )
    notes = models.CharField(max_length=500, blank=True, default="")

    class Meta:
        db_table = "liability_payments"
        indexes = [
            models.Index(fields=["liability", "date"]),
        ]

    def __str__(self):
        return f"Payment {self.amount} on {self.date}"


class CCStatement(BaseModel):
    """Monthly credit card statement/bill."""

    class StatementStatus(models.TextChoices):
        PENDING = "pending", "Pending"
        PAID = "paid", "Paid"
        PARTIAL = "partial", "Partially Paid"
        OVERDUE = "overdue", "Overdue"

    liability = models.ForeignKey(
        Liability, on_delete=models.CASCADE, related_name="cc_statements",
    )
    statement_date = models.DateField()
    due_date = models.DateField()
    total_due = models.DecimalField(max_digits=15, decimal_places=2)
    minimum_due = models.DecimalField(max_digits=15, decimal_places=2)
    emi_component = models.DecimalField(max_digits=15, decimal_places=2, default=Decimal("0.00"))
    regular_component = models.DecimalField(max_digits=15, decimal_places=2, default=Decimal("0.00"))
    amount_paid = models.DecimalField(max_digits=15, decimal_places=2, default=Decimal("0.00"))
    status = models.CharField(
        max_length=10, choices=StatementStatus.choices, default=StatementStatus.PENDING,
    )

    class Meta:
        db_table = "cc_statements"
        constraints = [
            models.UniqueConstraint(
                fields=["liability", "statement_date"],
                name="unique_cc_statement_per_date",
            )
        ]
        indexes = [
            models.Index(fields=["liability", "status"]),
        ]

    def __str__(self):
        return f"CC Statement {self.liability.name} - {self.statement_date}"
