"""Recurring engine — generation, approval, and posting workflow."""
from datetime import date, timedelta
from decimal import Decimal

from dateutil.relativedelta import relativedelta
from django.db import transaction as db_transaction
from django.utils import timezone

from apps.core.enums import (
    OccurrenceStatus,
    RecurrenceFrequency,
    RecurringStatus,
    TransactionStatus,
)
from apps.recurring.models import RecurringInstance, RecurringRule


class RecurringService:
    @staticmethod
    def create_rule(user, **validated_data) -> RecurringRule:
        """Create a recurring rule. Sets next_occurrence = start_date."""
        validated_data["next_occurrence"] = validated_data["start_date"]
        return RecurringRule.objects.create(user=user, **validated_data)

    @staticmethod
    def update_rule(rule: RecurringRule, **validated_data) -> RecurringRule:
        """Update a recurring rule."""
        for attr, value in validated_data.items():
            setattr(rule, attr, value)
        rule.save(update_fields=list(validated_data.keys()) + ["updated_at"])
        return rule

    @staticmethod
    def pause_rule(rule: RecurringRule, paused_until=None) -> RecurringRule:
        rule.status = RecurringStatus.PAUSED
        rule.paused_until = paused_until
        rule.save(update_fields=["status", "paused_until", "updated_at"])
        return rule

    @staticmethod
    def resume_rule(rule: RecurringRule, include_current_month: bool = False) -> RecurringRule:
        rule.status = RecurringStatus.ACTIVE
        rule.paused_until = None
        today = date.today()

        # Calculate the next valid occurrence
        if rule.next_occurrence < today:
            if include_current_month:
                # Create instance for current period and advance to next
                RecurringInstance.objects.get_or_create(
                    rule=rule,
                    scheduled_date=today,
                    defaults={"amount": rule.amount, "status": OccurrenceStatus.PENDING_APPROVAL},
                )
                rule.next_occurrence = RecurringService._calculate_next(today, rule.frequency)
            else:
                # Skip to next period
                next_date = rule.next_occurrence
                while next_date <= today:
                    next_date = RecurringService._calculate_next(next_date, rule.frequency)
                rule.next_occurrence = next_date

        rule.save(update_fields=["status", "paused_until", "next_occurrence", "updated_at"])
        return rule

    @staticmethod
    def cancel_rule(rule: RecurringRule) -> RecurringRule:
        rule.status = RecurringStatus.CANCELLED
        rule.save(update_fields=["status", "updated_at"])
        # Skip all pending instances
        RecurringInstance.objects.filter(
            rule=rule,
            status=OccurrenceStatus.PENDING_APPROVAL,
        ).update(
            status=OccurrenceStatus.SKIPPED,
            skipped_at=timezone.now(),
            skip_reason="Rule cancelled",
        )
        return rule

    @staticmethod
    def generate_instances(up_to_date: date = None) -> int:
        """
        The generation engine. Scans all ACTIVE rules where
        next_occurrence <= up_to_date and creates RecurringInstance records.
        Returns count of instances generated.
        """
        if up_to_date is None:
            up_to_date = date.today() + timedelta(days=7)

        # Auto-resume rules past their paused_until date
        expired_pauses = RecurringRule.objects.filter(
            status=RecurringStatus.PAUSED,
            paused_until__isnull=False,
            paused_until__lte=date.today(),
        )
        for rule in expired_pauses:
            RecurringService.resume_rule(rule, include_current_month=False)

        rules = RecurringRule.objects.filter(
            status=RecurringStatus.ACTIVE,
            next_occurrence__lte=up_to_date,
            is_deleted=False,
        )

        count = 0
        for rule in rules:
            with db_transaction.atomic():
                # Lock the rule row to prevent concurrent generation
                rule = RecurringRule.objects.select_for_update().get(pk=rule.pk)
                if rule.status != RecurringStatus.ACTIVE:
                    continue

                while rule.next_occurrence <= up_to_date:
                    # Idempotency check
                    instance, created = RecurringInstance.objects.get_or_create(
                        rule=rule,
                        scheduled_date=rule.next_occurrence,
                        defaults={"amount": rule.amount},
                    )
                    if created:
                        count += 1
                        if rule.auto_post:
                            RecurringService.approve_instance(instance)

                    # Advance next_occurrence
                    rule.next_occurrence = RecurringService._calculate_next(
                        rule.next_occurrence, rule.frequency
                    )

                    # Check end_date
                    if rule.end_date and rule.next_occurrence > rule.end_date:
                        rule.status = RecurringStatus.COMPLETED
                        break

                rule.save(update_fields=["next_occurrence", "status", "updated_at"])

        return count

    @staticmethod
    @db_transaction.atomic
    def approve_instance(
        instance: RecurringInstance, override_amount: Decimal = None
    ):
        """
        The posting workflow.
        1. Creates a ledger Transaction (directly OR via domain service for linked rules)
        2. Links the transaction to the instance
        3. Updates instance status to POSTED
        """
        from apps.ledger.services import TransactionService

        # Lock the instance row to prevent double-approval race condition
        instance = RecurringInstance.objects.select_for_update().get(pk=instance.pk)

        if instance.status not in (
            OccurrenceStatus.PENDING_APPROVAL,
            OccurrenceStatus.APPROVED,
        ):
            raise ValueError(
                f"Cannot approve instance with status '{instance.status}'."
            )

        rule = instance.rule
        amount = override_amount if override_amount else instance.amount

        # --- Determine if this is a linked SIP/EMI that should delegate to
        # --- the domain service for ledger creation (prevents double-posting)
        metadata = rule.metadata or {}
        recurring_cat = getattr(rule, "recurring_category", None)

        is_linked_sip = (
            recurring_cat == "sip"
            and rule.linked_investment_id
            and metadata.get("auto_record_buy", True)
        )
        is_cc_billing = bool(metadata.get("is_cc_billing")) and rule.linked_liability_id
        is_linked_emi = (
            recurring_cat == "emi"
            and rule.linked_liability_id
            and not is_cc_billing
            and metadata.get("auto_record_payment", True)
        )

        if is_linked_sip:
            # InvestmentService.record_buy() creates the ledger transaction.
            # Do NOT create a duplicate here.
            from apps.investments.services import InvestmentService
            inv_txn = InvestmentService.record_buy(
                rule.linked_investment, amount, instance.scheduled_date,
            )
            txn = inv_txn.ledger_transaction
            if txn:
                txn.recurring_instance = instance
                txn.save(update_fields=["recurring_instance", "updated_at"])
        elif is_linked_emi:
            # LiabilityService.record_payment() creates the ledger transaction.
            # Do NOT create a duplicate here.
            from apps.liabilities.services import LiabilityService
            payment = LiabilityService.record_payment(
                rule.linked_liability, amount, instance.scheduled_date,
            )
            txn = payment.ledger_transaction
            if txn:
                txn.recurring_instance = instance
                txn.save(update_fields=["recurring_instance", "updated_at"])
        else:
            # Non-linked rule (salary, rent, etc.) OR CC billing — create the
            # ledger transaction directly.
            description = rule.description_template or rule.name
            txn = TransactionService.create_transaction(
                user=rule.user,
                account=rule.account,
                transaction_type=rule.transaction_type,
                amount=amount,
                date=instance.scheduled_date,
                description=description,
                category=rule.category,
                to_account=rule.to_account,
                status=TransactionStatus.POSTED,
                recurring_instance=instance,
            )

            # CC billing → generate statement snapshot after creating the ledger entry
            if is_cc_billing:
                from apps.liabilities.services import LiabilityService
                LiabilityService.generate_cc_statement(rule.linked_liability)

        instance.posted_transaction = txn
        instance.amount = amount
        instance.status = OccurrenceStatus.POSTED
        instance.approved_at = timezone.now()
        instance.save(update_fields=[
            "posted_transaction", "amount", "status", "approved_at", "updated_at",
        ])

        return txn

    @staticmethod
    @db_transaction.atomic
    def skip_instance(instance: RecurringInstance, reason: str = ""):
        """Skip an instance. No transaction created."""
        # Lock the instance row to prevent race condition
        instance = RecurringInstance.objects.select_for_update().get(pk=instance.pk)
        if instance.status != OccurrenceStatus.PENDING_APPROVAL:
            raise ValueError("Only pending instances can be skipped.")
        instance.status = OccurrenceStatus.SKIPPED
        instance.skipped_at = timezone.now()
        instance.skip_reason = reason
        instance.save(update_fields=[
            "status", "skipped_at", "skip_reason", "updated_at",
        ])

    @staticmethod
    @db_transaction.atomic
    def create_tax_payment_rule(user, income_rule, tax_result, schedule, account_id, category_id=None, auto_post=False):
        """Create a recurring tax payment rule linked to an income rule."""
        from apps.core.enums import RecurrenceFrequency, RecurringCategory, TransactionType

        strategy = schedule["strategy"]
        if strategy == "annual" or schedule["per_payment_amount"] <= 0:
            return None  # No recurring rule needed

        freq_map = {"monthly": RecurrenceFrequency.MONTHLY, "quarterly": RecurrenceFrequency.QUARTERLY}
        frequency = freq_map.get(strategy, RecurrenceFrequency.MONTHLY)

        from datetime import date as date_cls
        first_date = date_cls.fromisoformat(schedule["first_payment_date"])
        fy = tax_result.get("financial_year", 2025)
        fy_end = date_cls(fy + 1, 3, 31)

        rule = RecurringRule.objects.create(
            user=user,
            name=f"Tax Payment: {income_rule.name}",
            transaction_type=TransactionType.EXPENSE,
            amount=schedule["per_payment_amount"],
            account_id=account_id,
            category_id=category_id,
            frequency=frequency,
            start_date=first_date,
            end_date=fy_end,
            next_occurrence=first_date,
            recurring_category=RecurringCategory.TAX_PAYMENT,
            linked_rule=income_rule,
            auto_post=auto_post,
            metadata={
                "linked_income_rule_id": str(income_rule.id),
                "tax_strategy": strategy,
                "annual_tax": float(tax_result.get("total_tax", 0)),
                "tds_accounted": float(tax_result.get("tds_already_paid", 0)),
                "remaining_tax": float(schedule["remaining_tax"]),
                "regime": tax_result.get("regime", "new"),
                "financial_year": fy,
            },
        )

        # Update income rule metadata with tax info
        income_rule.metadata = income_rule.metadata or {}
        income_rule.metadata["tax_calculated"] = True
        income_rule.metadata["tax_regime"] = tax_result.get("regime", "new")
        income_rule.metadata["annual_tax"] = float(tax_result.get("total_tax", 0))
        income_rule.metadata["post_tax_monthly"] = round(
            float(income_rule.amount) - float(tax_result.get("monthly_tax", 0)), 2
        )
        income_rule.metadata["linked_tax_rule_id"] = str(rule.id)
        income_rule.save(update_fields=["metadata", "updated_at"])

        return rule

    @staticmethod
    def _calculate_next(current: date, frequency: str) -> date:
        """Calculate the next occurrence date based on frequency."""
        freq = RecurrenceFrequency
        if frequency == freq.DAILY:
            return current + timedelta(days=1)
        elif frequency == freq.WEEKLY:
            return current + timedelta(weeks=1)
        elif frequency == freq.BIWEEKLY:
            return current + timedelta(weeks=2)
        elif frequency == freq.MONTHLY:
            return current + relativedelta(months=1)
        elif frequency == freq.QUARTERLY:
            return current + relativedelta(months=3)
        elif frequency == freq.SEMI_ANNUAL:
            return current + relativedelta(months=6)
        elif frequency == freq.ANNUAL:
            return current + relativedelta(years=1)
        return current + relativedelta(months=1)
