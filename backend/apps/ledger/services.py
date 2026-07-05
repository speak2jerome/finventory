"""Transaction service — central entry point for ALL financial events."""
from decimal import Decimal

from django.db import transaction as db_transaction
from django.db.models import F, Q, Sum

from apps.core.enums import TransactionStatus, TransactionType
from apps.ledger.models import Transaction


class TransactionService:
    """All financial mutations flow through this service."""

    # Transaction types that should NOT have a to_account
    _NON_TRANSFER_TYPES = {
        TransactionType.INCOME,
        TransactionType.EXPENSE,
        TransactionType.INVESTMENT_BUY,
        TransactionType.INVESTMENT_SELL,
        TransactionType.LIABILITY_PAYMENT,
        TransactionType.ADJUSTMENT,
    }

    @staticmethod
    @db_transaction.atomic
    def create_transaction(
        user,
        account,
        transaction_type: str,
        amount: Decimal,
        date,
        description: str,
        category=None,
        to_account=None,
        status: str = TransactionStatus.POSTED,
        recurring_instance=None,
        investment_holding=None,
        liability=None,
        notes: str = "",
        reference_number: str = "",
    ) -> Transaction:
        """
        Central entry point for ALL financial events.
        1. Validates type-specific rules
        2. Creates Transaction record
        3. If status=POSTED, applies balance effect
        4. Returns the transaction
        """
        # Validate transfer needs to_account
        if transaction_type == TransactionType.TRANSFER and not to_account:
            raise ValueError("Transfer requires a destination account.")
        if transaction_type == TransactionType.TRANSFER and account == to_account:
            raise ValueError("Cannot transfer to the same account.")

        # Reject to_account on non-transfer transaction types
        if transaction_type in TransactionService._NON_TRANSFER_TYPES and to_account:
            raise ValueError(
                f"to_account is not allowed for '{transaction_type}' transactions."
            )

        # Validate currency match for transfers
        if transaction_type == TransactionType.TRANSFER and to_account:
            if account.currency != to_account.currency:
                raise ValueError(
                    "Transfer between accounts with different currencies is not supported. "
                    f"Source: {account.currency}, Destination: {to_account.currency}."
                )

        # Validate category ownership
        if category is not None:
            if category.user is not None and category.user != user:
                raise ValueError("Category does not belong to this user.")

        txn = Transaction.objects.create(
            user=user,
            account=account,
            transaction_type=transaction_type,
            status=status,
            amount=amount,
            date=date,
            description=description,
            notes=notes,
            category=category,
            to_account=to_account,
            recurring_instance=recurring_instance,
            investment_holding=investment_holding,
            liability=liability,
            reference_number=reference_number,
        )

        if status == TransactionStatus.POSTED:
            TransactionService._apply_balance_effect(txn)

        return txn

    @staticmethod
    def _apply_balance_effect(txn: Transaction):
        """
        Adjust account balances based on transaction type.
        Uses select_for_update() + F() expressions for safe concurrent updates.
        """
        from apps.accounts.models import Account

        tt = TransactionType
        if txn.transaction_type == tt.INCOME:
            acct = Account.objects.select_for_update().get(pk=txn.account_id)
            Account.objects.filter(pk=acct.pk).update(
                balance=F("balance") + txn.amount
            )
        elif txn.transaction_type == tt.EXPENSE:
            acct = Account.objects.select_for_update().get(pk=txn.account_id)
            Account.objects.filter(pk=acct.pk).update(
                balance=F("balance") - txn.amount
            )
        elif txn.transaction_type == tt.TRANSFER:
            # Lock both accounts in consistent order to avoid deadlocks
            accts = list(
                Account.objects.select_for_update()
                .filter(pk__in=[txn.account_id, txn.to_account_id])
                .order_by("pk")
            )
            Account.objects.filter(pk=txn.account_id).update(
                balance=F("balance") - txn.amount
            )
            Account.objects.filter(pk=txn.to_account_id).update(
                balance=F("balance") + txn.amount
            )
        elif txn.transaction_type == tt.INVESTMENT_BUY:
            acct = Account.objects.select_for_update().get(pk=txn.account_id)
            Account.objects.filter(pk=acct.pk).update(
                balance=F("balance") - txn.amount
            )
        elif txn.transaction_type == tt.INVESTMENT_SELL:
            acct = Account.objects.select_for_update().get(pk=txn.account_id)
            Account.objects.filter(pk=acct.pk).update(
                balance=F("balance") + txn.amount
            )
        elif txn.transaction_type == tt.LIABILITY_PAYMENT:
            acct = Account.objects.select_for_update().get(pk=txn.account_id)
            Account.objects.filter(pk=acct.pk).update(
                balance=F("balance") - txn.amount
            )
        elif txn.transaction_type == tt.ADJUSTMENT:
            # Adjustment amount can be positive (increase) or negative (decrease)
            acct = Account.objects.select_for_update().get(pk=txn.account_id)
            Account.objects.filter(pk=acct.pk).update(
                balance=F("balance") + txn.amount
            )

    @staticmethod
    @db_transaction.atomic
    def void_transaction(txn_or_pk, reason: str = "") -> Transaction:
        """
        Reverse balance effect and mark as VOIDED.
        Uses select_for_update() to prevent double-void race conditions.
        Does NOT delete the record.
        """
        # Re-fetch the transaction with a row-level lock to prevent races
        pk = txn_or_pk.pk if hasattr(txn_or_pk, "pk") else txn_or_pk
        txn = Transaction.objects.select_for_update().get(pk=pk)

        if txn.status != TransactionStatus.POSTED:
            raise ValueError("Only posted transactions can be voided.")

        TransactionService._reverse_balance_effect(txn)
        txn.status = TransactionStatus.VOIDED
        txn.notes = f"{txn.notes}\n[VOIDED] {reason}".strip()
        txn.save(update_fields=["status", "notes", "updated_at"])
        return txn

    @staticmethod
    def _reverse_balance_effect(txn: Transaction):
        """Reverse the balance changes made by a posted transaction."""
        from apps.accounts.models import Account

        tt = TransactionType
        if txn.transaction_type == tt.INCOME:
            acct = Account.objects.select_for_update().get(pk=txn.account_id)
            Account.objects.filter(pk=acct.pk).update(
                balance=F("balance") - txn.amount
            )
        elif txn.transaction_type == tt.EXPENSE:
            acct = Account.objects.select_for_update().get(pk=txn.account_id)
            Account.objects.filter(pk=acct.pk).update(
                balance=F("balance") + txn.amount
            )
        elif txn.transaction_type == tt.TRANSFER:
            # Lock both accounts in consistent order to avoid deadlocks
            accts = list(
                Account.objects.select_for_update()
                .filter(pk__in=[txn.account_id, txn.to_account_id])
                .order_by("pk")
            )
            Account.objects.filter(pk=txn.account_id).update(
                balance=F("balance") + txn.amount
            )
            Account.objects.filter(pk=txn.to_account_id).update(
                balance=F("balance") - txn.amount
            )
        elif txn.transaction_type == tt.INVESTMENT_BUY:
            acct = Account.objects.select_for_update().get(pk=txn.account_id)
            Account.objects.filter(pk=acct.pk).update(
                balance=F("balance") + txn.amount
            )
        elif txn.transaction_type == tt.INVESTMENT_SELL:
            acct = Account.objects.select_for_update().get(pk=txn.account_id)
            Account.objects.filter(pk=acct.pk).update(
                balance=F("balance") - txn.amount
            )
        elif txn.transaction_type == tt.LIABILITY_PAYMENT:
            acct = Account.objects.select_for_update().get(pk=txn.account_id)
            Account.objects.filter(pk=acct.pk).update(
                balance=F("balance") + txn.amount
            )
        elif txn.transaction_type == tt.ADJUSTMENT:
            acct = Account.objects.select_for_update().get(pk=txn.account_id)
            Account.objects.filter(pk=acct.pk).update(
                balance=F("balance") - txn.amount
            )

    @staticmethod
    def get_balance_summary(user) -> dict:
        """Summary of income, expenses, and net for posted transactions."""
        qs = Transaction.objects.filter(
            user=user,
            status=TransactionStatus.POSTED,
            is_deleted=False,
        )
        total_income = qs.filter(
            transaction_type=TransactionType.INCOME
        ).aggregate(total=Sum("amount"))["total"] or Decimal("0.00")

        total_expenses = qs.filter(
            transaction_type=TransactionType.EXPENSE
        ).aggregate(total=Sum("amount"))["total"] or Decimal("0.00")

        return {
            "total_income": total_income,
            "total_expenses": total_expenses,
            "net": total_income - total_expenses,
        }
