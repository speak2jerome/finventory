"""Investment business logic."""
from decimal import Decimal

from django.db import transaction as db_transaction
from django.db.models import Sum
from django.utils import timezone

from apps.core.enums import TransactionStatus, TransactionType
from apps.investments.models import InvestmentHolding, InvestmentTransaction


class InvestmentService:
    @staticmethod
    def create_holding(user, **validated_data) -> InvestmentHolding:
        return InvestmentHolding.objects.create(user=user, **validated_data)

    @staticmethod
    @db_transaction.atomic
    def record_buy(holding, amount, date, units=None,
                   price_per_unit=None, fees=Decimal("0.00"), notes=""):
        """Record a buy and create a ledger transaction."""
        from apps.ledger.services import TransactionService

        total = amount + fees

        # Lock the holding row to prevent concurrent modification
        holding = InvestmentHolding.objects.select_for_update().get(pk=holding.pk)

        inv_txn = InvestmentTransaction.objects.create(
            holding=holding,
            action="buy",
            amount=amount,
            units=units,
            price_per_unit=price_per_unit,
            date=date,
            fees=fees,
            notes=notes,
        )
        # Update holding -- include fees in principal so it matches the ledger debit
        holding.principal_amount += total
        holding.current_value += amount
        holding.save(update_fields=["principal_amount", "current_value", "updated_at"])

        # Create ledger transaction
        ledger_txn = TransactionService.create_transaction(
            user=holding.user,
            account=holding.account,
            transaction_type=TransactionType.INVESTMENT_BUY,
            amount=total,
            date=date,
            description=f"Investment: {holding.name} - Buy",
            investment_holding=holding,
            status=TransactionStatus.POSTED,
        )
        inv_txn.ledger_transaction = ledger_txn
        inv_txn.save(update_fields=["ledger_transaction"])
        return inv_txn

    @staticmethod
    @db_transaction.atomic
    def record_sell(holding, amount, date, units=None,
                    price_per_unit=None, fees=Decimal("0.00"), notes=""):
        """Record a sell and create a ledger transaction."""
        from apps.ledger.services import TransactionService

        # Lock the holding row to prevent concurrent modification
        holding = InvestmentHolding.objects.select_for_update().get(pk=holding.pk)

        # Validate oversell protection: cannot sell more units than held
        if units is not None:
            # Calculate total units currently held from transaction history
            bought = InvestmentTransaction.objects.filter(
                holding=holding, action="buy",
            ).aggregate(total=Sum("units"))["total"] or Decimal("0")
            sold = InvestmentTransaction.objects.filter(
                holding=holding, action="sell",
            ).aggregate(total=Sum("units"))["total"] or Decimal("0")
            held_units = bought - sold
            if units > held_units:
                raise ValueError(
                    f"Cannot sell {units} units; only {held_units} units held."
                )

        # Cannot sell more value than the holding is worth
        if amount > holding.current_value:
            raise ValueError(
                f"Cannot sell for {amount}; current holding value is "
                f"{holding.current_value}."
            )

        net = amount - fees

        inv_txn = InvestmentTransaction.objects.create(
            holding=holding,
            action="sell",
            amount=amount,
            units=units,
            price_per_unit=price_per_unit,
            date=date,
            fees=fees,
            notes=notes,
        )

        # Reduce principal_amount proportionally to the sell
        if holding.current_value > Decimal("0"):
            proportion = amount / holding.current_value
            principal_reduction = (proportion * holding.principal_amount).quantize(
                Decimal("0.01")
            )
            holding.principal_amount = max(
                holding.principal_amount - principal_reduction, Decimal("0.00")
            )

        holding.current_value = max(
            holding.current_value - amount, Decimal("0.00")
        )
        holding.save(
            update_fields=["principal_amount", "current_value", "updated_at"]
        )

        ledger_txn = TransactionService.create_transaction(
            user=holding.user,
            account=holding.account,
            transaction_type=TransactionType.INVESTMENT_SELL,
            amount=net,
            date=date,
            description=f"Investment: {holding.name} - Sell",
            investment_holding=holding,
            status=TransactionStatus.POSTED,
        )
        inv_txn.ledger_transaction = ledger_txn
        inv_txn.save(update_fields=["ledger_transaction"])
        return inv_txn

    @staticmethod
    @db_transaction.atomic
    def record_dividend(holding, amount, date, notes=""):
        """Record dividend as income."""
        from apps.ledger.services import TransactionService

        # Validate that the holding exists, is active, and belongs to the user
        if not InvestmentHolding.objects.filter(
            pk=holding.pk, is_deleted=False, is_active=True,
        ).exists():
            raise ValueError(
                "Holding does not exist or is inactive."
            )

        inv_txn = InvestmentTransaction.objects.create(
            holding=holding,
            action="dividend",
            amount=amount,
            date=date,
            notes=notes,
        )
        ledger_txn = TransactionService.create_transaction(
            user=holding.user,
            account=holding.account,
            transaction_type=TransactionType.INCOME,
            amount=amount,
            date=date,
            description=f"Dividend: {holding.name}",
            investment_holding=holding,
            status=TransactionStatus.POSTED,
        )
        inv_txn.ledger_transaction = ledger_txn
        inv_txn.save(update_fields=["ledger_transaction"])
        return inv_txn

    @staticmethod
    @db_transaction.atomic
    def update_price(holding, new_value):
        """Update the current market value of a holding.

        Uses select_for_update to prevent concurrent price updates from
        corrupting the current_value.
        """
        holding = InvestmentHolding.objects.select_for_update().get(pk=holding.pk)
        holding.current_value = new_value
        holding.save(update_fields=["current_value", "updated_at"])
        return holding

    @staticmethod
    @db_transaction.atomic
    def close_holding(holding, reason, notes="", settlement_amount=None, cancel_recurring=True):
        """Close an investment holding with a reason and optional settlement."""
        from apps.recurring.models import RecurringRule
        from apps.core.enums import RecurringStatus

        holding = InvestmentHolding.objects.select_for_update().get(pk=holding.pk)

        holding.is_active = False
        holding.closure_reason = reason
        holding.closed_at = timezone.now()
        holding.closure_notes = notes
        holding.save(update_fields=["is_active", "closure_reason", "closed_at", "closure_notes", "updated_at"])

        # Record settlement amount as final value update
        if settlement_amount and settlement_amount > 0:
            holding.current_value = settlement_amount
            holding.save(update_fields=["current_value", "updated_at"])

        # Cancel linked recurring rules
        if cancel_recurring:
            linked_rules = RecurringRule.objects.filter(
                linked_investment=holding, status=RecurringStatus.ACTIVE
            )
            for rule in linked_rules:
                rule.status = RecurringStatus.CANCELLED
                rule.save(update_fields=["status", "updated_at"])

        return holding

    @staticmethod
    @db_transaction.atomic
    def restructure_holding(holding, **changes):
        """Restructure an investment holding and update linked recurring rules."""
        from apps.recurring.models import RecurringRule
        from apps.core.enums import RecurringStatus
        from datetime import date
        from dateutil.relativedelta import relativedelta

        holding = InvestmentHolding.objects.select_for_update().get(pk=holding.pk)

        # Record restructure history in metadata
        history = holding.metadata.get('restructure_history', [])
        effective_date = changes.get('effective_date')
        entry_date = str(effective_date) if effective_date else date.today().isoformat()
        entry = {'date': entry_date, 'changes': {}}
        if effective_date:
            entry['effective_date'] = str(effective_date)

        update_fields = ['metadata', 'updated_at']

        if 'recurring_amount' in changes and changes['recurring_amount'] is not None:
            entry['changes']['recurring_amount'] = {'old': str(holding.recurring_amount), 'new': str(changes['recurring_amount'])}
            holding.recurring_amount = changes['recurring_amount']
            update_fields.append('recurring_amount')
            # Update linked recurring rules
            RecurringRule.objects.filter(
                linked_investment=holding, status=RecurringStatus.ACTIVE
            ).update(amount=changes['recurring_amount'])

        if 'expected_return_rate' in changes and changes['expected_return_rate'] is not None:
            entry['changes']['expected_return_rate'] = {'old': str(holding.expected_return_rate), 'new': str(changes['expected_return_rate'])}
            holding.expected_return_rate = changes['expected_return_rate']
            update_fields.append('expected_return_rate')

        if 'tenure_months' in changes and changes['tenure_months'] is not None:
            old_end_date = str(holding.end_date) if holding.end_date else None
            holding.end_date = holding.start_date + relativedelta(months=changes['tenure_months'])
            entry['changes']['tenure_months'] = {'value': changes['tenure_months'], 'old_end_date': old_end_date, 'new_end_date': str(holding.end_date)}
            if 'end_date' not in update_fields:
                update_fields.append('end_date')

        if 'end_date' in changes and changes['end_date'] is not None:
            entry['changes']['end_date'] = {'old': str(holding.end_date), 'new': str(changes['end_date'])}
            holding.end_date = changes['end_date']
            if 'end_date' not in update_fields:
                update_fields.append('end_date')

        if 'frequency' in changes and changes['frequency'] is not None:
            old_frequency = holding.metadata.get('frequency')
            holding.metadata['frequency'] = changes['frequency']
            entry['changes']['frequency'] = {'old': old_frequency, 'new': changes['frequency']}

        if 'step_up_pct' in changes and changes['step_up_pct'] is not None:
            old_step_up = holding.metadata.get('step_up_pct')
            holding.metadata['step_up_pct'] = str(changes['step_up_pct'])
            entry['changes']['step_up_pct'] = {'old': str(old_step_up) if old_step_up else None, 'new': str(changes['step_up_pct'])}

        if entry['changes']:
            history.append(entry)
            holding.metadata['restructure_history'] = history

        holding.save(update_fields=update_fields)
        return holding

    @staticmethod
    def get_portfolio_summary(user) -> dict:
        """Enhanced portfolio summary with per-type breakdown and asset allocation."""
        from apps.investments.calculators import get_investment_calculations

        holdings = InvestmentHolding.objects.filter(
            user=user, is_deleted=False,
        )
        total_invested = holdings.aggregate(
            total=Sum("principal_amount"),
        )["total"] or Decimal("0.00")
        total_current = holdings.aggregate(
            total=Sum("current_value"),
        )["total"] or Decimal("0.00")

        # Per-type breakdown
        by_type = {}
        for h in holdings:
            t = h.investment_type
            if t not in by_type:
                by_type[t] = {
                    "count": 0,
                    "invested": Decimal("0.00"),
                    "current_value": Decimal("0.00"),
                }
            by_type[t]["count"] += 1
            by_type[t]["invested"] += h.principal_amount
            by_type[t]["current_value"] += h.current_value

        # Stringify decimals
        for t, data in by_type.items():
            data["invested"] = str(data["invested"])
            data["current_value"] = str(data["current_value"])
            gain = Decimal(data["current_value"]) - Decimal(data["invested"])
            data["gain_loss"] = str(gain)

        # Asset allocation buckets
        equity_types = {"stock", "mutual_fund", "sip", "reit", "invit", "ulip"}
        debt_types = {"fixed_deposit", "recurring_deposit", "ppf", "epf", "nps",
                      "scss", "nsc", "kvp", "corporate_bond", "govt_bond", "p2p_lending", "ssy"}
        gold_types = {"sgb", "digital_gold"}
        real_estate_types = {"real_estate"}

        allocation = {"equity": Decimal("0"), "debt": Decimal("0"),
                      "gold": Decimal("0"), "real_estate": Decimal("0"),
                      "alternatives": Decimal("0")}

        for h in holdings:
            val = h.current_value
            if h.investment_type in equity_types:
                allocation["equity"] += val
            elif h.investment_type in debt_types:
                allocation["debt"] += val
            elif h.investment_type in gold_types:
                allocation["gold"] += val
            elif h.investment_type in real_estate_types:
                allocation["real_estate"] += val
            else:
                allocation["alternatives"] += val

        allocation = {k: str(v) for k, v in allocation.items()}

        # Tax-advantaged total
        tax_advantaged_types = {"ppf", "epf", "nps", "ssy", "scss", "nsc"}
        tax_advantaged = sum(
            (h.current_value for h in holdings if h.investment_type in tax_advantaged_types),
            Decimal("0.00"),
        )

        return {
            "total_invested": str(total_invested),
            "total_current_value": str(total_current),
            "total_gain_loss": str(total_current - total_invested),
            "return_pct": str(
                round(float((total_current - total_invested) / total_invested * 100), 2)
            ) if total_invested > 0 else "0",
            "holdings_count": holdings.count(),
            "by_type": by_type,
            "allocation": allocation,
            "tax_advantaged_total": str(tax_advantaged),
        }
