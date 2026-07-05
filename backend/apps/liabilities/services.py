"""Liability business logic."""
from datetime import date
from decimal import Decimal
import math

from django.db import transaction as db_transaction
from django.db.models import Sum
from django.utils import timezone

from apps.core.enums import TransactionStatus, TransactionType
from apps.liabilities.models import Liability, LiabilityPayment


class LiabilityService:
    @staticmethod
    @db_transaction.atomic
    def create_liability(user, **validated_data) -> Liability:
        if "current_balance" not in validated_data:
            validated_data["current_balance"] = validated_data["original_amount"]
        liability = Liability.objects.create(user=user, **validated_data)

        # Auto-create a recurring EMI rule if emi_amount is set
        if liability.emi_amount and liability.emi_amount > 0:
            LiabilityService._create_emi_recurring_rule(liability)

        # Auto-create CC billing cycle rule
        if liability.liability_type == "credit_card":
            billing_day = (liability.metadata or {}).get("billing_cycle_date")
            if billing_day:
                LiabilityService._create_cc_billing_recurring_rule(liability, billing_day)

        return liability

    @staticmethod
    def _create_emi_recurring_rule(liability: Liability):
        """Create a monthly recurring rule linked to the liability for EMI tracking."""
        from apps.recurring.services import RecurringService
        from apps.core.enums import RecurrenceFrequency, RecurringCategory

        RecurringService.create_rule(
            user=liability.user,
            name=f"EMI: {liability.name}",
            transaction_type=TransactionType.EXPENSE,
            amount=liability.emi_amount,
            account=liability.payment_account or liability.user.accounts.first(),
            frequency=RecurrenceFrequency.MONTHLY,
            start_date=liability.start_date,
            end_date=liability.end_date,
            recurring_category=RecurringCategory.EMI,
            linked_liability=liability,
            metadata={"auto_record_payment": True},
        )

    @staticmethod
    @db_transaction.atomic
    def record_payment(liability, amount, date,
                       principal_amount=None, interest_amount=None, notes=""):
        """Record a payment and create a ledger transaction."""
        from apps.ledger.services import TransactionService

        # Lock the liability row to prevent concurrent payment corruption
        liability = Liability.objects.select_for_update().get(pk=liability.pk)

        # Determine principal/interest split
        if principal_amount is not None and interest_amount is not None:
            # Both provided -- validate they sum to the total amount
            if principal_amount + interest_amount != amount:
                raise ValueError(
                    f"principal_amount ({principal_amount}) + interest_amount "
                    f"({interest_amount}) must equal amount ({amount})."
                )
        elif principal_amount is not None:
            # Only principal provided; derive interest
            interest_amount = amount - principal_amount
        elif interest_amount is not None:
            # Only interest provided; derive principal
            principal_amount = amount - interest_amount
        else:
            # Neither provided -- calculate from the liability's interest rate
            monthly_rate = liability.interest_rate / Decimal("100") / Decimal("12")
            interest_amount = (
                liability.current_balance * monthly_rate
            ).quantize(Decimal("0.01"))
            principal_amount = amount - interest_amount

            # Safety: if calculated interest exceeds the payment, the entire
            # payment goes to interest (no principal reduction).
            if principal_amount < Decimal("0"):
                interest_amount = amount
                principal_amount = Decimal("0.00")

        # Overpayment protection: principal portion cannot exceed outstanding balance
        if principal_amount > liability.current_balance:
            raise ValueError(
                f"Principal payment of {principal_amount} exceeds the outstanding "
                f"balance of {liability.current_balance}."
            )

        # Lock the payment account to prevent concurrent balance corruption
        account = liability.payment_account
        if account:
            from apps.accounts.models import Account
            account = Account.objects.select_for_update().get(pk=account.pk)

        payment = LiabilityPayment.objects.create(
            liability=liability,
            amount=amount,
            principal_amount=principal_amount,
            interest_amount=interest_amount,
            date=date,
            notes=notes,
        )

        # Reduce outstanding balance by principal
        liability.current_balance -= principal_amount
        if liability.current_balance <= 0:
            liability.current_balance = Decimal("0.00")
            liability.is_active = False
        liability.save(update_fields=["current_balance", "is_active", "updated_at"])

        # Create ledger transaction
        if account:
            ledger_txn = TransactionService.create_transaction(
                user=liability.user,
                account=account,
                transaction_type=TransactionType.LIABILITY_PAYMENT,
                amount=amount,
                date=date,
                description=f"Payment: {liability.name}",
                liability=liability,
                status=TransactionStatus.POSTED,
            )
            payment.ledger_transaction = ledger_txn
            payment.save(update_fields=["ledger_transaction"])

        return payment

    @staticmethod
    @db_transaction.atomic
    def close_liability(liability, reason, notes="", settlement_amount=None, cancel_recurring=True, foreclosure_charges=None):
        """Close a liability with a reason and optional final payment."""
        from apps.recurring.models import RecurringRule
        from apps.core.enums import RecurringStatus

        liability = Liability.objects.select_for_update().get(pk=liability.pk)

        # Record final payment if settlement amount provided (before zeroing balance)
        if settlement_amount and settlement_amount > 0:
            from datetime import date
            LiabilityService.record_payment(liability, amount=settlement_amount, date=date.today())
            # Re-fetch after payment (balance may have changed)
            liability = Liability.objects.select_for_update().get(pk=liability.pk)

        liability.is_active = False
        liability.closure_reason = reason
        liability.closed_at = timezone.now()
        liability.closure_notes = notes
        liability.current_balance = Decimal("0.00")

        # Store foreclosure charges for audit
        if foreclosure_charges:
            if not liability.metadata:
                liability.metadata = {}
            liability.metadata["closure_details"] = {"foreclosure_charges": foreclosure_charges}

        liability.save(update_fields=["is_active", "closure_reason", "closed_at", "closure_notes", "current_balance", "metadata", "updated_at"])

        # Cancel linked recurring rules
        if cancel_recurring:
            linked_rules = RecurringRule.objects.filter(
                linked_liability=liability, status=RecurringStatus.ACTIVE
            )
            for rule in linked_rules:
                rule.status = RecurringStatus.CANCELLED
                rule.save(update_fields=["status", "updated_at"])

        return liability

    @staticmethod
    @db_transaction.atomic
    def restructure_liability(liability, **changes):
        """Restructure a liability and update linked recurring rules."""
        from apps.recurring.models import RecurringRule
        from apps.core.enums import RecurringStatus
        from datetime import date
        from dateutil.relativedelta import relativedelta

        liability = Liability.objects.select_for_update().get(pk=liability.pk)

        history = liability.metadata.get('restructure_history', [])
        effective_date = changes.get('effective_date')
        entry_date = str(effective_date) if effective_date else date.today().isoformat()
        entry = {'date': entry_date, 'changes': {}}
        if effective_date:
            entry['effective_date'] = str(effective_date)

        update_fields = ['metadata', 'updated_at']

        if 'emi_amount' in changes and changes['emi_amount'] is not None:
            entry['changes']['emi_amount'] = {'old': str(liability.emi_amount), 'new': str(changes['emi_amount'])}
            liability.emi_amount = changes['emi_amount']
            update_fields.append('emi_amount')
            # Update linked EMI recurring rules
            RecurringRule.objects.filter(
                linked_liability=liability, status=RecurringStatus.ACTIVE
            ).update(amount=changes['emi_amount'])

        if 'interest_rate' in changes and changes['interest_rate'] is not None:
            entry['changes']['interest_rate'] = {'old': str(liability.interest_rate), 'new': str(changes['interest_rate'])}
            liability.interest_rate = changes['interest_rate']
            update_fields.append('interest_rate')

        if 'tenure_months' in changes and changes['tenure_months'] is not None:
            entry['changes']['tenure_months'] = {'old': str(liability.tenure_months), 'new': str(changes['tenure_months'])}
            liability.tenure_months = changes['tenure_months']
            update_fields.append('tenure_months')
            # Recalculate end_date
            if liability.start_date:
                liability.end_date = liability.start_date + relativedelta(months=changes['tenure_months'])
                update_fields.append('end_date')

        if 'top_up_amount' in changes and changes['top_up_amount'] is not None:
            top_up = changes['top_up_amount']
            entry['changes']['top_up'] = {'amount': str(top_up), 'old_balance': str(liability.current_balance)}
            liability.current_balance += top_up
            liability.original_amount += top_up
            update_fields.extend(['current_balance', 'original_amount'])

        # Balance transfer support
        if 'balance_transfer' in changes and changes['balance_transfer'] is not None:
            bt = changes['balance_transfer']
            bt_entry = {}

            if 'new_lender' in bt and bt['new_lender']:
                bt_entry['old_lender'] = liability.lender_name
                bt_entry['new_lender'] = bt['new_lender']
                liability.lender_name = bt['new_lender']
                if 'lender_name' not in update_fields:
                    update_fields.append('lender_name')

            if 'new_rate' in bt and bt['new_rate'] is not None:
                bt_entry['old_rate'] = str(liability.interest_rate)
                bt_entry['new_rate'] = str(bt['new_rate'])
                liability.interest_rate = Decimal(str(bt['new_rate']))
                if 'interest_rate' not in update_fields:
                    update_fields.append('interest_rate')

            if 'processing_fee' in bt and bt['processing_fee'] is not None:
                fee = Decimal(str(bt['processing_fee']))
                bt_entry['processing_fee'] = str(fee)
                liability.current_balance += fee
                liability.original_amount += fee
                if 'current_balance' not in update_fields:
                    update_fields.append('current_balance')
                if 'original_amount' not in update_fields:
                    update_fields.append('original_amount')

            if bt_entry:
                entry['changes']['balance_transfer'] = bt_entry

        if entry['changes']:
            history.append(entry)
            liability.metadata['restructure_history'] = history

        liability.save(update_fields=list(set(update_fields)))
        return liability

    @staticmethod
    def get_payoff_projection(liability) -> dict:
        """Estimate months to payoff based on current payment pattern."""
        if not liability.emi_amount or liability.emi_amount <= 0:
            return {"months_to_payoff": None, "total_interest": None, "payoff_date": None}

        balance = float(liability.current_balance)
        rate = float(liability.interest_rate) / 100 / 12  # monthly rate
        emi = float(liability.emi_amount)

        if rate == 0:
            months = math.ceil(balance / emi) if emi > 0 else None
            total_interest = Decimal("0.00")
        else:
            if emi <= balance * rate:
                return {"months_to_payoff": None, "total_interest": None, "payoff_date": None}
            months = math.ceil(
                -math.log(1 - (balance * rate / emi)) / math.log(1 + rate)
            )
            total_interest = Decimal(str(round(emi * months - balance, 2)))

        from datetime import date
        from dateutil.relativedelta import relativedelta
        payoff_date = date.today() + relativedelta(months=months)

        return {
            "months_to_payoff": months,
            "total_interest": str(total_interest),
            "payoff_date": payoff_date.isoformat(),
        }

    @staticmethod
    def get_debt_summary(user) -> dict:
        """Debt summary for a user."""
        liabilities = Liability.objects.filter(
            user=user, is_active=True, is_deleted=False,
        )
        total_debt = liabilities.aggregate(
            total=Sum("current_balance"),
        )["total"] or Decimal("0.00")
        total_emi = liabilities.exclude(emi_amount__isnull=True).aggregate(
            total=Sum("emi_amount"),
        )["total"] or Decimal("0.00")

        return {
            "total_outstanding": total_debt,
            "total_emi": total_emi,
            "liabilities_count": liabilities.count(),
        }

    @staticmethod
    def generate_cc_statement(cc_liability):
        """Generate a CC statement snapshot for the current billing cycle."""
        from apps.liabilities.models import CCStatement
        from datetime import timedelta

        metadata = cc_liability.metadata or {}
        min_pmt_pct = Decimal(str(metadata.get("minimum_payment_pct", 5))) / 100

        # Aggregate active CC EMI installments
        cc_emis = cc_liability.cc_emis.filter(is_active=True, is_deleted=False)
        emi_component = sum(
            (emi.emi_amount or Decimal("0")) for emi in cc_emis
        )

        total_due = cc_liability.current_balance
        regular_component = max(Decimal("0"), total_due - emi_component)
        minimum_due = max(
            total_due * min_pmt_pct,
            emi_component + Decimal("100"),
            Decimal("100"),
        )
        minimum_due = min(minimum_due, total_due).quantize(Decimal("0.01"))

        today = date.today()
        due_date = today + timedelta(days=20)

        statement, created = CCStatement.objects.update_or_create(
            liability=cc_liability,
            statement_date=today,
            defaults={
                "due_date": due_date,
                "total_due": total_due,
                "minimum_due": minimum_due,
                "emi_component": emi_component,
                "regular_component": regular_component,
            },
        )
        return statement

    @staticmethod
    @db_transaction.atomic
    def record_cc_payment(cc_liability, amount, pay_date, statement_id=None, notes=""):
        """CC-specific payment with statement tracking."""
        from apps.liabilities.models import CCStatement

        # Find relevant statement
        statement = None
        if statement_id:
            statement = CCStatement.objects.filter(pk=statement_id, liability=cc_liability).first()
        else:
            statement = CCStatement.objects.filter(
                liability=cc_liability,
                status__in=["pending", "partial", "overdue"],
            ).order_by("statement_date").first()

        # CC payments are all principal (interest accrues on balance, not split at payment time)
        payment = LiabilityService.record_payment(
            cc_liability, amount=Decimal(str(amount)), date=pay_date,
            principal_amount=Decimal(str(amount)), interest_amount=Decimal("0"),
            notes=notes,
        )

        # Update statement status
        if statement:
            statement.amount_paid += Decimal(str(amount))
            if statement.amount_paid >= statement.total_due:
                statement.status = "paid"
            elif statement.amount_paid >= statement.minimum_due:
                statement.status = "partial"
            statement.save(update_fields=["amount_paid", "status", "updated_at"])

        return payment

    @staticmethod
    @db_transaction.atomic
    def create_cc_emi(parent_cc, purchase_description, amount, tenure_months, interest_rate=Decimal("0"), processing_fee=Decimal("0")):
        """Convert a CC purchase to EMI — creates a child liability."""
        amount = Decimal(str(amount))
        interest_rate = Decimal(str(interest_rate))
        tenure_months = int(tenure_months)

        monthly_rate = interest_rate / Decimal("100") / Decimal("12")
        if monthly_rate > 0:
            factor = (1 + monthly_rate) ** tenure_months
            emi = amount * monthly_rate * factor / (factor - 1)
        else:
            emi = amount / tenure_months
        emi = emi.quantize(Decimal("0.01"))

        child = LiabilityService.create_liability(
            user=parent_cc.user,
            name=f"CC EMI: {purchase_description}",
            liability_type="credit_card",
            lender_name=parent_cc.lender_name,
            original_amount=amount,
            current_balance=amount,
            interest_rate=interest_rate,
            tenure_months=tenure_months,
            emi_amount=emi,
            start_date=date.today(),
            payment_account=parent_cc.payment_account,
            parent_credit_card=parent_cc,
            metadata={
                "is_cc_emi": True,
                "purchase_description": purchase_description,
                "processing_fee": str(processing_fee),
            },
        )
        return child

    @staticmethod
    def _create_cc_billing_recurring_rule(liability, billing_day):
        """Create a monthly recurring rule for CC billing cycle."""
        from apps.recurring.services import RecurringService
        from apps.core.enums import RecurrenceFrequency, RecurringCategory
        from dateutil.relativedelta import relativedelta

        today = date.today()
        if today.day >= billing_day:
            first_date = (today + relativedelta(months=1)).replace(day=min(billing_day, 28))
        else:
            first_date = today.replace(day=min(billing_day, 28))

        RecurringService.create_rule(
            user=liability.user,
            name=f"CC Bill: {liability.name}",
            transaction_type=TransactionType.EXPENSE,
            amount=Decimal("0"),
            account=liability.payment_account or liability.user.accounts.first(),
            frequency=RecurrenceFrequency.MONTHLY,
            start_date=first_date,
            recurring_category=RecurringCategory.EMI,
            linked_liability=liability,
            metadata={"is_cc_billing": True, "billing_cycle_date": billing_day},
        )
