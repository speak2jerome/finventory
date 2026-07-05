"""Goal business logic."""
from datetime import date
from decimal import Decimal

from django.db import transaction as db_transaction

from apps.core.enums import GoalStatus
from apps.goals.models import Goal, GoalContribution


class GoalService:
    @staticmethod
    def create_goal(user, **validated_data) -> Goal:
        return Goal.objects.create(user=user, **validated_data)

    @staticmethod
    @db_transaction.atomic
    def add_contribution(goal, amount, contrib_date, transaction=None, notes=""):
        # Re-fetch with row-level lock to prevent race conditions
        goal = Goal.objects.select_for_update().get(pk=goal.pk)

        # Only ACTIVE goals can receive contributions
        if goal.status != GoalStatus.ACTIVE:
            raise ValueError(
                f"Cannot contribute to a goal with status '{goal.status}'. "
                "Only active goals accept contributions."
            )

        # Prevent over-contribution
        remaining = goal.target_amount - goal.current_amount
        if amount > remaining:
            raise ValueError(
                f"Contribution of {amount} exceeds the remaining amount "
                f"of {remaining} needed to reach the target."
            )

        contribution = GoalContribution.objects.create(
            goal=goal,
            amount=amount,
            date=contrib_date,
            ledger_transaction=transaction,
            notes=notes,
        )
        goal.current_amount += amount

        # Auto-complete goal when target is reached
        if goal.current_amount >= goal.target_amount:
            goal.status = GoalStatus.ACHIEVED

        goal.save(update_fields=["current_amount", "status", "updated_at"])
        return contribution

    @staticmethod
    def get_goal_progress(goal) -> dict:
        pct = float(goal.current_amount / goal.target_amount * 100) if goal.target_amount > 0 else 0
        remaining = goal.target_amount - goal.current_amount

        monthly_needed = None
        on_track = None
        if goal.target_date:
            today = date.today()
            months_left = (goal.target_date.year - today.year) * 12 + (goal.target_date.month - today.month)
            if months_left > 0:
                monthly_needed = remaining / months_left
                elapsed_months = (today.year - goal.created_at.year) * 12 + (today.month - goal.created_at.month)
                total_months = elapsed_months + months_left
                expected_pct = (elapsed_months / total_months * 100) if total_months > 0 else 0
                on_track = pct >= expected_pct

        return {
            "percentage": round(pct, 1),
            "remaining": str(remaining),
            "monthly_needed": str(monthly_needed) if monthly_needed else None,
            "on_track": on_track,
        }

    @staticmethod
    def abandon_goal(goal) -> Goal:
        goal.status = GoalStatus.ABANDONED
        goal.save(update_fields=["status", "updated_at"])
        return goal
