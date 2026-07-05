"""Account business logic."""
from datetime import date
from decimal import Decimal

from django.db import transaction

from apps.accounts.models import Account


class AccountService:
    @staticmethod
    @transaction.atomic
    def create_account(user, **validated_data) -> Account:
        """Create an account. Sets balance via an adjustment transaction for audit trail."""
        from apps.core.enums import TransactionStatus, TransactionType
        from apps.ledger.services import TransactionService

        initial_balance = validated_data.get("initial_balance", Decimal("0.00"))
        # Start with zero balance; the adjustment transaction will set it
        validated_data["balance"] = Decimal("0.00")
        account = Account.objects.create(user=user, **validated_data)

        # Create an adjustment transaction to record the initial balance
        if initial_balance > Decimal("0.00"):
            TransactionService.create_transaction(
                user=user,
                account=account,
                transaction_type=TransactionType.ADJUSTMENT,
                amount=initial_balance,
                date=date.today(),
                description=f"Initial balance for {account.name}",
                status=TransactionStatus.POSTED,
            )

        return account

    @staticmethod
    def update_account(account: Account, **validated_data) -> Account:
        """Update mutable fields. Balance is NEVER directly writable."""
        validated_data.pop("balance", None)
        validated_data.pop("initial_balance", None)
        for attr, value in validated_data.items():
            setattr(account, attr, value)
        account.save(update_fields=list(validated_data.keys()) + ["updated_at"])
        return account

    @staticmethod
    @transaction.atomic
    def recalculate_balance(account: Account) -> Decimal:
        """Recompute balance from initial_balance + all POSTED transactions."""
        from apps.core.enums import TransactionStatus, TransactionType
        from apps.ledger.models import Transaction
        from django.db.models import Sum, Q, Case, When, Value, DecimalField

        # Lock the account row to prevent concurrent balance modifications
        account = Account.objects.select_for_update().get(pk=account.pk)

        # Credits: income, investment_sell, transfers IN
        credits = Transaction.objects.filter(
            Q(account=account, transaction_type__in=[
                TransactionType.INCOME,
                TransactionType.INVESTMENT_SELL,
                TransactionType.ADJUSTMENT,
            ]) |
            Q(to_account=account, transaction_type=TransactionType.TRANSFER),
            status=TransactionStatus.POSTED,
            is_deleted=False,
        ).aggregate(total=Sum("amount"))["total"] or Decimal("0.00")

        # Debits: expense, investment_buy, liability_payment, transfers OUT
        debits = Transaction.objects.filter(
            account=account,
            transaction_type__in=[
                TransactionType.EXPENSE,
                TransactionType.INVESTMENT_BUY,
                TransactionType.LIABILITY_PAYMENT,
                TransactionType.TRANSFER,
            ],
            status=TransactionStatus.POSTED,
            is_deleted=False,
        ).aggregate(total=Sum("amount"))["total"] or Decimal("0.00")

        new_balance = account.initial_balance + credits - debits
        account.balance = new_balance
        account.save(update_fields=["balance", "updated_at"])
        return new_balance

    @staticmethod
    def soft_delete_account(account: Account):
        """Soft delete an account."""
        account.soft_delete()
