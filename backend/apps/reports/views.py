"""Report views."""
from datetime import date, timedelta

from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.ledger.models import Transaction
from apps.reports.services import ReportService


def _parse_dates(request):
    """Parse start_date and end_date from query params with defaults."""
    today = date.today()
    date_from = request.query_params.get("start_date", today.replace(day=1).isoformat())
    date_to = request.query_params.get("end_date", today.isoformat())
    return date_from, date_to


class IncomeVsExpenseView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        date_from, date_to = _parse_dates(request)
        data = ReportService.income_vs_expense(request.user, date_from, date_to)
        return Response(data)


class SpendingByCategoryView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        date_from, date_to = _parse_dates(request)
        data = ReportService.spending_by_category(request.user, date_from, date_to)
        return Response(data)


class IncomeByCategoryView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        date_from, date_to = _parse_dates(request)
        data = ReportService.income_by_category(request.user, date_from, date_to)
        return Response(data)


class CashFlowView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        date_from, date_to = _parse_dates(request)

        txns = Transaction.objects.filter(
            user=request.user,
            date__gte=date_from,
            date__lte=date_to,
            status="posted",
            is_deleted=False,
        ).select_related("category")

        income_by_category = {}
        expense_by_category = {}
        for txn in txns:
            cat = txn.category.name if txn.category else "Uncategorized"
            if txn.transaction_type == "income":
                income_by_category[cat] = income_by_category.get(cat, 0) + float(txn.amount)
            else:
                expense_by_category[cat] = expense_by_category.get(cat, 0) + float(txn.amount)

        total_income = sum(income_by_category.values())
        total_expenses = sum(expense_by_category.values())

        return Response({
            "total_income": round(total_income, 2),
            "total_expenses": round(total_expenses, 2),
            "net_savings": round(total_income - total_expenses, 2),
            "savings_rate": round(
                (total_income - total_expenses) / total_income * 100
                if total_income > 0 else 0, 1
            ),
            "income_breakdown": [
                {"category": k, "amount": round(v, 2)}
                for k, v in sorted(income_by_category.items(), key=lambda x: -x[1])
            ],
            "expense_breakdown": [
                {"category": k, "amount": round(v, 2)}
                for k, v in sorted(expense_by_category.items(), key=lambda x: -x[1])
            ],
        })


class CashflowDiagramView(APIView):
    """Sankey-style cashflow diagram data."""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        start_date, end_date = _parse_dates(request)
        transactions = Transaction.objects.filter(
            user=request.user,
            date__gte=start_date,
            date__lte=end_date,
            status="posted",
            is_deleted=False,
        ).select_related("account", "category")

        nodes = []
        links = []
        node_index = {}

        def get_or_create_node(name, node_type):
            key = f"{node_type}:{name}"
            if key not in node_index:
                node_index[key] = len(nodes)
                nodes.append({"name": name, "type": node_type})
            return node_index[key]

        link_map = {}
        total_income = 0
        total_expenses = 0

        for txn in transactions:
            amount = float(txn.amount)
            account_name = txn.account.name if txn.account else "Unknown"
            category_name = txn.category.name if txn.category else "Uncategorized"

            if txn.transaction_type == "income":
                src = get_or_create_node(category_name, "income")
                tgt = get_or_create_node(account_name, "account")
                key = (src, tgt)
                link_map[key] = link_map.get(key, 0) + amount
                total_income += amount
            elif txn.transaction_type == "expense":
                src = get_or_create_node(account_name, "account")
                tgt = get_or_create_node(category_name, "expense")
                key = (src, tgt)
                link_map[key] = link_map.get(key, 0) + amount
                total_expenses += amount
            elif txn.transaction_type == "transfer":
                src = get_or_create_node(account_name, "account")
                to_name = txn.to_account.name if txn.to_account else "Unknown"
                tgt = get_or_create_node(to_name, "account")
                key = (src, tgt)
                link_map[key] = link_map.get(key, 0) + amount
            elif txn.transaction_type == "liability_payment":
                src = get_or_create_node(account_name, "account")
                tgt = get_or_create_node(category_name, "liability")
                key = (src, tgt)
                link_map[key] = link_map.get(key, 0) + amount
                total_expenses += amount
            elif txn.transaction_type == "investment_buy":
                src = get_or_create_node(account_name, "account")
                tgt = get_or_create_node(category_name, "investment")
                key = (src, tgt)
                link_map[key] = link_map.get(key, 0) + amount
            elif txn.transaction_type == "investment_sell":
                src = get_or_create_node(category_name, "investment")
                tgt = get_or_create_node(account_name, "account")
                key = (src, tgt)
                link_map[key] = link_map.get(key, 0) + amount

        # Add liability payments
        from apps.liabilities.models import LiabilityPayment
        liab_payments = LiabilityPayment.objects.filter(
            liability__user=request.user,
            date__gte=start_date,
            date__lte=end_date,
        ).select_related("liability", "liability__payment_account")

        for pmt in liab_payments:
            amount = float(pmt.amount)
            account_name = (
                pmt.liability.payment_account.name
                if pmt.liability.payment_account
                else "Unknown Account"
            )
            loan_group = get_or_create_node("Loan Repayments", "expense")
            loan_node = get_or_create_node(pmt.liability.name, "liability")
            src = get_or_create_node(account_name, "account")
            # account → Loan Repayments
            key1 = (src, loan_group)
            link_map[key1] = link_map.get(key1, 0) + amount
            # Loan Repayments → specific loan
            key2 = (loan_group, loan_node)
            link_map[key2] = link_map.get(key2, 0) + amount
            total_expenses += amount

        # Add investment transactions
        from apps.investments.models import InvestmentTransaction
        inv_txns = InvestmentTransaction.objects.filter(
            holding__user=request.user,
            date__gte=start_date,
            date__lte=end_date,
        ).select_related("holding", "holding__account")

        for itxn in inv_txns:
            amount = float(itxn.amount)
            account_name = itxn.holding.account.name if itxn.holding.account else "Unknown Account"
            if itxn.action in ("buy",):
                inv_group = get_or_create_node("Investments", "expense")
                inv_node = get_or_create_node(itxn.holding.name, "investment")
                src = get_or_create_node(account_name, "account")
                key1 = (src, inv_group)
                link_map[key1] = link_map.get(key1, 0) + amount
                key2 = (inv_group, inv_node)
                link_map[key2] = link_map.get(key2, 0) + amount
            elif itxn.action in ("sell", "dividend"):
                inv_node = get_or_create_node(itxn.holding.name, "investment")
                tgt = get_or_create_node(account_name, "account")
                key = (inv_node, tgt)
                link_map[key] = link_map.get(key, 0) + amount
                total_income += amount

        links = [
            {"source": s, "target": t, "value": round(v, 2)}
            for (s, t), v in link_map.items()
            if v > 0
        ]

        response_data = {
            "nodes": nodes,
            "links": links,
            "summary": {
                "total_income": round(total_income, 2),
                "total_expenses": round(total_expenses, 2),
                "net_savings": round(total_income - total_expenses, 2),
            },
        }

        if not nodes:
            response_data["note"] = (
                "No financial activity in this period. "
                "Add transactions to see cashflow."
            )

        return Response(response_data)


class CalendarEventsView(APIView):
    """Unified calendar events from all financial sources."""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        start_date = request.query_params.get("start_date")
        end_date = request.query_params.get("end_date")

        if not start_date or not end_date:
            today = date.today()
            start_date = today.replace(day=1).isoformat()
            end_date = (
                (today.replace(day=1) + timedelta(days=32)).replace(day=1).isoformat()
            )

        start = date.fromisoformat(start_date)
        end = date.fromisoformat(end_date)
        user = request.user
        events = []

        # 1. Recurring instances
        from apps.recurring.models import RecurringInstance

        instances = RecurringInstance.objects.filter(
            rule__user=user,
            scheduled_date__gte=start,
            scheduled_date__lte=end,
        ).select_related("rule", "rule__category")

        for inst in instances:
            events.append({
                "date": inst.scheduled_date.isoformat(),
                "type": "recurring",
                "name": inst.rule.name,
                "amount": float(inst.amount),
                "category": (
                    inst.rule.category.name
                    if inst.rule.category
                    else inst.rule.recurring_category
                ),
                "transaction_type": inst.rule.transaction_type,
                "status": inst.status,
                "recurring_category": inst.rule.recurring_category,
            })

        # 2. Posted transactions
        transactions = Transaction.objects.filter(
            user=user,
            date__gte=start,
            date__lte=end,
            status="posted",
            is_deleted=False,
        ).select_related("category")

        for txn in transactions:
            events.append({
                "date": txn.date.isoformat(),
                "type": "transaction",
                "name": txn.description or (
                    txn.category.name if txn.category else "Transaction"
                ),
                "amount": float(txn.amount),
                "category": txn.category.name if txn.category else "Uncategorized",
                "transaction_type": txn.transaction_type,
                "status": "posted",
            })

        # 3. Liability payments
        from apps.liabilities.models import LiabilityPayment

        payments = LiabilityPayment.objects.filter(
            liability__user=user,
            date__gte=start,
            date__lte=end,
        ).select_related("liability")

        for pmt in payments:
            events.append({
                "date": pmt.date.isoformat(),
                "type": "emi_payment",
                "name": pmt.liability.name,
                "amount": float(pmt.amount),
                "category": "Loan Payment",
                "transaction_type": "expense",
                "status": "posted",
            })

        # 4. Investment transactions
        from apps.investments.models import InvestmentTransaction

        inv_txns = InvestmentTransaction.objects.filter(
            holding__user=user,
            date__gte=start,
            date__lte=end,
        ).select_related("holding")

        for itxn in inv_txns:
            events.append({
                "date": itxn.date.isoformat(),
                "type": "investment",
                "name": f"{itxn.get_action_display()}: {itxn.holding.name}",
                "amount": float(itxn.amount),
                "category": "Investment",
                "transaction_type": (
                    "income" if itxn.action in ("sell", "dividend") else "expense"
                ),
                "status": "posted",
            })

        # Sort by date
        events.sort(key=lambda e: e["date"])

        # Month summary
        total_income = sum(
            e["amount"] for e in events if e["transaction_type"] == "income"
        )
        total_expenses = sum(
            e["amount"] for e in events if e["transaction_type"] == "expense"
        )

        return Response({
            "events": events,
            "summary": {
                "total_income": round(total_income, 2),
                "total_expenses": round(total_expenses, 2),
                "net": round(total_income - total_expenses, 2),
                "event_count": len(events),
            },
        })
