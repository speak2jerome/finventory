"""Wealth engine — net worth computation, snapshots, and recommendations."""
from datetime import date
from decimal import Decimal

from django.db.models import Sum

from apps.accounts.models import Account
from apps.core.enums import AccountType
from apps.investments.models import InvestmentHolding
from apps.liabilities.models import Liability
from apps.wealth.models import NetWorthSnapshot


class WealthService:
    @staticmethod
    def compute_current_net_worth(user) -> dict:
        """Real-time net worth computation from source data."""
        # Asset accounts
        asset_types = [
            AccountType.CHECKING, AccountType.SAVINGS,
            AccountType.CASH, AccountType.OTHER,
        ]
        account_assets = Account.objects.filter(
            user=user, is_active=True, is_deleted=False,
            account_type__in=asset_types,
        ).aggregate(total=Sum("balance"))["total"] or Decimal("0.00")

        # Investment value
        investment_value = InvestmentHolding.objects.filter(
            user=user, is_deleted=False,
        ).aggregate(total=Sum("current_value"))["total"] or Decimal("0.00")

        total_assets = account_assets + investment_value

        # Liabilities
        total_liabilities = Liability.objects.filter(
            user=user, is_active=True, is_deleted=False,
        ).aggregate(total=Sum("current_balance"))["total"] or Decimal("0.00")

        net_worth = total_assets - total_liabilities

        # Detailed breakdowns for frontend allocation charts
        accounts_list = list(
            Account.objects.filter(
                user=user, is_active=True, is_deleted=False,
                account_type__in=asset_types,
            ).values("id", "name", "balance", "account_type")
        )
        for a in accounts_list:
            a["balance"] = str(a["balance"])
            a["type"] = a.pop("account_type")
            a["id"] = str(a["id"])

        investments_list = list(
            InvestmentHolding.objects.filter(
                user=user, is_deleted=False,
            ).values("id", "name", "current_value", "investment_type")
        )
        for i in investments_list:
            i["current_value"] = str(i["current_value"])
            i["type"] = i.pop("investment_type")
            i["id"] = str(i["id"])

        liabilities_list = list(
            Liability.objects.filter(
                user=user, is_active=True, is_deleted=False,
            ).values("id", "name", "current_balance", "liability_type")
        )
        for l in liabilities_list:
            l["current_balance"] = str(l["current_balance"])
            l["type"] = l.pop("liability_type")
            l["id"] = str(l["id"])

        # Investment breakdown by type
        investment_by_type = {}
        for inv in investments_list:
            t = inv["type"]
            if t not in investment_by_type:
                investment_by_type[t] = Decimal("0")
            investment_by_type[t] += Decimal(inv["current_value"])
        investment_by_type = {k: str(v) for k, v in investment_by_type.items()}

        # Liability breakdown by type
        liability_by_type = {}
        for lib in liabilities_list:
            t = lib["type"]
            if t not in liability_by_type:
                liability_by_type[t] = Decimal("0")
            liability_by_type[t] += Decimal(lib["current_balance"])
        liability_by_type = {k: str(v) for k, v in liability_by_type.items()}

        return {
            "total_assets": str(total_assets),
            "account_assets": str(account_assets),
            "investment_value": str(investment_value),
            "total_liabilities": str(total_liabilities),
            "net_worth": str(net_worth),
            "accounts": accounts_list,
            "investments": investments_list,
            "liabilities": liabilities_list,
            "investment_by_type": investment_by_type,
            "liability_by_type": liability_by_type,
        }

    @staticmethod
    def take_snapshot(user, snapshot_date=None) -> NetWorthSnapshot:
        """Persist a net worth snapshot. Idempotent per user+date."""
        if snapshot_date is None:
            snapshot_date = date.today()

        data = WealthService.compute_current_net_worth(user)
        snapshot, _ = NetWorthSnapshot.objects.update_or_create(
            user=user,
            date=snapshot_date,
            defaults={
                "total_assets": Decimal(data["total_assets"]),
                "total_liabilities": Decimal(data["total_liabilities"]),
                "net_worth": Decimal(data["net_worth"]),
                "asset_breakdown": {
                    "accounts": data["account_assets"],
                    "investments": data["investment_value"],
                },
                "liability_breakdown": {},
            },
        )
        return snapshot

    @staticmethod
    def get_net_worth_history(user, months=12) -> list:
        """Return time-series of net worth snapshots."""
        from dateutil.relativedelta import relativedelta
        start = date.today() - relativedelta(months=months)
        snapshots = NetWorthSnapshot.objects.filter(
            user=user, date__gte=start,
        ).order_by("date").values("date", "net_worth", "total_assets", "total_liabilities")
        return list(snapshots)

    @staticmethod
    def get_recommendations(user) -> list:
        """Rule-based financial recommendations."""
        recommendations = []
        from apps.ledger.services import TransactionService

        # Check emergency fund
        data = WealthService.compute_current_net_worth(user)
        account_assets = Decimal(data["account_assets"])
        summary = TransactionService.get_balance_summary(user)
        avg_monthly_expense = summary["total_expenses"]  # Rough estimate

        if avg_monthly_expense > 0 and account_assets < avg_monthly_expense * 3:
            recommendations.append({
                "type": "emergency_fund",
                "priority": "high",
                "title": "Build Emergency Fund",
                "description": "Your liquid savings cover less than 3 months of expenses. Aim for 3-6 months.",
            })

        # High-interest debt
        high_rate_debts = Liability.objects.filter(
            user=user, is_active=True, is_deleted=False, interest_rate__gt=10,
        )
        if high_rate_debts.exists():
            recommendations.append({
                "type": "high_interest_debt",
                "priority": "high",
                "title": "Prioritize High-Interest Debt",
                "description": f"You have {high_rate_debts.count()} debt(s) with >10% interest rate. Consider paying these off first.",
            })

        # Savings rate
        if summary["total_income"] > 0:
            savings_rate = float((summary["total_income"] - summary["total_expenses"]) / summary["total_income"] * 100)
            if savings_rate < 20:
                recommendations.append({
                    "type": "low_savings_rate",
                    "priority": "medium",
                    "title": "Increase Savings Rate",
                    "description": f"Your savings rate is {savings_rate:.0f}%. Aim for at least 20%.",
                })

        return recommendations

    @staticmethod
    def get_health_score(user) -> dict:
        """Financial health score 0-100."""
        score = 0
        components = []

        data = WealthService.compute_current_net_worth(user)
        net_worth = Decimal(data["net_worth"])
        total_liabilities = Decimal(data["total_liabilities"])
        total_assets = Decimal(data["total_assets"])

        # Net worth positive: 25 pts
        nw_score = 25 if net_worth > 0 else max(0, 25 + int(net_worth / 1000))
        components.append({"name": "Net Worth", "score": nw_score, "max": 25})
        score += nw_score

        # Debt ratio: 25 pts
        if total_assets > 0:
            debt_ratio = float(total_liabilities / total_assets)
            dr_score = max(0, int(25 * (1 - debt_ratio)))
        else:
            dr_score = 0 if total_liabilities > 0 else 25
        components.append({"name": "Debt Ratio", "score": dr_score, "max": 25})
        score += dr_score

        # Savings rate: 25 pts
        from apps.ledger.services import TransactionService
        summary = TransactionService.get_balance_summary(user)
        if summary["total_income"] > 0:
            sr = float((summary["total_income"] - summary["total_expenses"]) / summary["total_income"])
            sr_score = min(25, max(0, int(sr * 125)))
        else:
            sr_score = 0
        components.append({"name": "Savings Rate", "score": sr_score, "max": 25})
        score += sr_score

        # Emergency fund: 25 pts
        account_assets = Decimal(data["account_assets"])
        monthly_exp = summary["total_expenses"]
        if monthly_exp > 0:
            months_covered = float(account_assets / monthly_exp)
            ef_score = min(25, int(months_covered / 6 * 25))
        else:
            ef_score = 25
        components.append({"name": "Emergency Fund", "score": ef_score, "max": 25})
        score += ef_score

        return {
            "overall_score": min(100, score),
            "components": {
                "net_worth_score": nw_score,
                "debt_ratio_score": dr_score,
                "savings_rate_score": sr_score,
                "emergency_fund_score": ef_score,
            },
        }
