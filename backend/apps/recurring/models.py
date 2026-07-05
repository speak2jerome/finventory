"""Recurring financial entry models."""
from decimal import Decimal

from django.conf import settings
from django.db import models

from apps.core.enums import (
    OccurrenceStatus,
    RecurrenceFrequency,
    RecurringCategory,
    RecurringStatus,
    TransactionType,
)
from apps.core.models import BaseModel, SoftDeleteModel
from apps.core.validators import validate_positive_amount


class RecurringRule(SoftDeleteModel):
    """Template for a recurring financial entry."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="recurring_rules",
        db_index=True,
    )
    name = models.CharField(max_length=200)
    transaction_type = models.CharField(
        max_length=25, choices=TransactionType.choices,
    )
    amount = models.DecimalField(
        max_digits=15, decimal_places=2, validators=[validate_positive_amount],
    )
    account = models.ForeignKey(
        "accounts.Account",
        on_delete=models.PROTECT,
        related_name="recurring_rules",
    )
    to_account = models.ForeignKey(
        "accounts.Account",
        on_delete=models.PROTECT,
        null=True, blank=True,
        related_name="recurring_rules_incoming",
    )
    category = models.ForeignKey(
        "categories.Category",
        on_delete=models.SET_NULL,
        null=True, blank=True,
    )
    frequency = models.CharField(
        max_length=15, choices=RecurrenceFrequency.choices,
    )
    start_date = models.DateField()
    end_date = models.DateField(null=True, blank=True)
    next_occurrence = models.DateField(db_index=True)
    status = models.CharField(
        max_length=15,
        choices=RecurringStatus.choices,
        default=RecurringStatus.ACTIVE,
        db_index=True,
    )
    paused_until = models.DateField(null=True, blank=True)
    recurring_category = models.CharField(
        max_length=20, choices=RecurringCategory.choices,
        default=RecurringCategory.OTHER,
    )
    linked_investment = models.ForeignKey(
        "investments.InvestmentHolding",
        on_delete=models.SET_NULL,
        null=True, blank=True,
        related_name="recurring_rules",
    )
    linked_liability = models.ForeignKey(
        "liabilities.Liability",
        on_delete=models.SET_NULL,
        null=True, blank=True,
        related_name="recurring_rules",
    )
    linked_goal = models.ForeignKey(
        "goals.Goal",
        on_delete=models.SET_NULL,
        null=True, blank=True,
        related_name="recurring_rules",
    )
    linked_rule = models.ForeignKey(
        "self",
        on_delete=models.SET_NULL,
        null=True, blank=True,
        related_name="dependent_rules",
    )
    auto_post = models.BooleanField(default=False)
    description_template = models.CharField(max_length=500, blank=True, default="")

    # Category-specific fields stored as JSON for flexibility
    metadata = models.JSONField(default=dict, blank=True)

    class Meta:
        db_table = "recurring_rules"
        indexes = [
            models.Index(fields=["user", "status"]),
            models.Index(fields=["next_occurrence", "status"]),
        ]

    def __str__(self):
        return f"{self.name} ({self.frequency})"


class RecurringInstance(BaseModel):
    """A generated occurrence of a recurring rule for a specific period."""

    rule = models.ForeignKey(
        RecurringRule,
        on_delete=models.CASCADE,
        related_name="instances",
        db_index=True,
    )
    scheduled_date = models.DateField(db_index=True)
    amount = models.DecimalField(max_digits=15, decimal_places=2)
    status = models.CharField(
        max_length=20,
        choices=OccurrenceStatus.choices,
        default=OccurrenceStatus.PENDING_APPROVAL,
        db_index=True,
    )
    posted_transaction = models.OneToOneField(
        "ledger.Transaction",
        on_delete=models.SET_NULL,
        null=True, blank=True,
        related_name="source_recurring_instance",
    )
    approved_at = models.DateTimeField(null=True, blank=True)
    skipped_at = models.DateTimeField(null=True, blank=True)
    skip_reason = models.CharField(max_length=300, blank=True, default="")

    class Meta:
        db_table = "recurring_instances"
        constraints = [
            models.UniqueConstraint(
                fields=["rule", "scheduled_date"],
                name="unique_instance_per_rule_date",
            )
        ]
        indexes = [
            models.Index(fields=["status", "scheduled_date"]),
        ]

    def __str__(self):
        return f"{self.rule.name} due {self.scheduled_date} ({self.status})"
