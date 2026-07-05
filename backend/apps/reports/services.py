"""Report services — aggregation and analytics."""
from datetime import date
from decimal import Decimal

from django.db.models import Sum, Q
from django.db.models.functions import TruncMonth

from apps.core.enums import TransactionStatus, TransactionType
from apps.ledger.models import Transaction


class ReportService:
    @staticmethod
    def income_vs_expense(user, date_from, date_to) -> list:
        """Monthly income vs expense breakdown."""
        qs = Transaction.objects.filter(
            user=user,
            status=TransactionStatus.POSTED,
            is_deleted=False,
            date__gte=date_from,
            date__lte=date_to,
            transaction_type__in=[TransactionType.INCOME, TransactionType.EXPENSE],
        ).annotate(
            month=TruncMonth("date"),
        ).values("month").annotate(
            total_income=Sum("amount", filter=Q(transaction_type=TransactionType.INCOME)),
            total_expense=Sum("amount", filter=Q(transaction_type=TransactionType.EXPENSE)),
        ).order_by("month")

        results = []
        for row in qs:
            income = row["total_income"] or Decimal("0.00")
            expense = row["total_expense"] or Decimal("0.00")
            results.append({
                "month": row["month"].isoformat(),
                "income": str(income),
                "expense": str(expense),
                "net": str(income - expense),
            })
        return results

    @staticmethod
    def spending_by_category(user, date_from, date_to) -> list:
        """Expense breakdown by category."""
        qs = Transaction.objects.filter(
            user=user,
            status=TransactionStatus.POSTED,
            is_deleted=False,
            transaction_type=TransactionType.EXPENSE,
            date__gte=date_from,
            date__lte=date_to,
        ).values(
            "category__id", "category__name",
        ).annotate(
            total=Sum("amount"),
        ).order_by("-total")

        return [
            {
                "category_id": str(row["category__id"]) if row["category__id"] else None,
                "category_name": row["category__name"] or "Uncategorized",
                "total": str(row["total"]),
            }
            for row in qs
        ]

    @staticmethod
    def income_by_category(user, date_from, date_to) -> list:
        """Income breakdown by category."""
        qs = Transaction.objects.filter(
            user=user,
            status=TransactionStatus.POSTED,
            is_deleted=False,
            transaction_type=TransactionType.INCOME,
            date__gte=date_from,
            date__lte=date_to,
        ).values(
            "category__id", "category__name",
        ).annotate(
            total=Sum("amount"),
        ).order_by("-total")

        return [
            {
                "category_id": str(row["category__id"]) if row["category__id"] else None,
                "category_name": row["category__name"] or "Uncategorized",
                "total": str(row["total"]),
            }
            for row in qs
        ]

    @staticmethod
    def cash_flow(user, date_from, date_to) -> dict:
        """Cash flow summary."""
        qs = Transaction.objects.filter(
            user=user,
            status=TransactionStatus.POSTED,
            is_deleted=False,
            date__gte=date_from,
            date__lte=date_to,
        )
        inflows = qs.filter(
            transaction_type__in=[TransactionType.INCOME, TransactionType.INVESTMENT_SELL],
        ).aggregate(total=Sum("amount"))["total"] or Decimal("0.00")

        outflows = qs.filter(
            transaction_type__in=[
                TransactionType.EXPENSE, TransactionType.INVESTMENT_BUY,
                TransactionType.LIABILITY_PAYMENT,
            ],
        ).aggregate(total=Sum("amount"))["total"] or Decimal("0.00")

        return {
            "inflows": str(inflows),
            "outflows": str(outflows),
            "net_flow": str(inflows - outflows),
        }
