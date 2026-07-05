"""Admin portal services."""
from django.contrib.auth import get_user_model
from django.db.models import Count, Sum
from django.utils import timezone
from datetime import timedelta

User = get_user_model()


class AdminDashboardService:
    @staticmethod
    def get_platform_stats() -> dict:
        total_users = User.objects.count()
        active_30d = User.objects.filter(
            last_login__gte=timezone.now() - timedelta(days=30),
        ).count()

        from apps.ledger.models import Transaction
        total_transactions = Transaction.objects.count()

        return {
            "total_users": total_users,
            "active_users_30d": active_30d,
            "total_transactions": total_transactions,
        }

    @staticmethod
    def get_user_overview(user) -> dict:
        from apps.accounts.models import Account
        from apps.ledger.models import Transaction
        from apps.recurring.models import RecurringRule
        from apps.investments.models import InvestmentHolding
        from apps.liabilities.models import Liability

        return {
            "accounts_count": Account.objects.filter(user=user, is_deleted=False).count(),
            "transactions_count": Transaction.objects.filter(user=user, is_deleted=False).count(),
            "recurring_rules_count": RecurringRule.objects.filter(user=user, is_deleted=False).count(),
            "investments_count": InvestmentHolding.objects.filter(user=user, is_deleted=False).count(),
            "liabilities_count": Liability.objects.filter(user=user, is_deleted=False).count(),
        }
