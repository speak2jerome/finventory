"""Financial goal models."""
from decimal import Decimal

from django.conf import settings
from django.db import models

from apps.core.enums import GoalStatus, GoalType
from apps.core.models import BaseModel, SoftDeleteModel


class Goal(SoftDeleteModel):
    """A user's financial goal (savings target, debt payoff, etc.)."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="goals",
        db_index=True,
    )
    name = models.CharField(max_length=200)
    target_amount = models.DecimalField(max_digits=15, decimal_places=2)
    current_amount = models.DecimalField(
        max_digits=15, decimal_places=2, default=Decimal("0.00"),
    )
    currency = models.CharField(max_length=3, default="INR")
    target_date = models.DateField(null=True, blank=True)
    status = models.CharField(
        max_length=15, choices=GoalStatus.choices, default=GoalStatus.ACTIVE,
    )
    linked_account = models.ForeignKey(
        "accounts.Account",
        on_delete=models.SET_NULL,
        null=True, blank=True,
        related_name="goals",
    )
    goal_type = models.CharField(
        max_length=20, choices=GoalType.choices, default=GoalType.CUSTOM,
    )
    icon = models.CharField(max_length=50, blank=True, default="")
    color = models.CharField(max_length=7, blank=True, default="#3B82F6")
    notes = models.TextField(blank=True, default="")

    # Goal-type-specific fields stored as JSON for flexibility
    metadata = models.JSONField(default=dict, blank=True)

    # For debt_freedom goals — track which liabilities to pay off
    linked_liabilities = models.ManyToManyField(
        "liabilities.Liability", blank=True, related_name="linked_goals",
    )
    linked_investments = models.ManyToManyField(
        "investments.InvestmentHolding", blank=True, related_name="linked_goals",
    )

    class Meta:
        db_table = "goals"
        indexes = [
            models.Index(fields=["user", "status"]),
        ]

    def __str__(self):
        return self.name


class GoalContribution(BaseModel):
    """A contribution towards a financial goal."""

    goal = models.ForeignKey(
        Goal, on_delete=models.CASCADE, related_name="contributions",
    )
    amount = models.DecimalField(max_digits=15, decimal_places=2)
    date = models.DateField()
    ledger_transaction = models.ForeignKey(
        "ledger.Transaction",
        on_delete=models.SET_NULL,
        null=True, blank=True,
        related_name="goal_contributions",
    )
    notes = models.CharField(max_length=300, blank=True, default="")

    class Meta:
        db_table = "goal_contributions"

    def __str__(self):
        return f"{self.amount} towards {self.goal.name}"
