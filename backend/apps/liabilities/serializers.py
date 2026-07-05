"""Liability serializers."""
from decimal import Decimal

from rest_framework import serializers

from apps.core.metadata_validators import validate_metadata
from apps.liabilities.models import CCStatement, Liability, LiabilityPayment


class LiabilityCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Liability
        fields = [
            "name", "liability_type", "lender_name",
            "original_amount", "current_balance",
            "interest_rate", "tenure_months", "emi_amount",
            "start_date", "end_date", "payment_account",
            "metadata", "notes",
        ]

    def validate(self, data):
        liability_type = data.get("liability_type")
        metadata = data.get("metadata", {})
        if liability_type and metadata:
            data["metadata"] = validate_metadata("liability", liability_type, metadata)
        return data


class LiabilitySerializer(serializers.ModelSerializer):
    payment_account_name = serializers.SerializerMethodField()
    progress_pct = serializers.SerializerMethodField()

    class Meta:
        model = Liability
        fields = [
            "id", "name", "liability_type", "lender_name",
            "original_amount", "current_balance",
            "interest_rate", "tenure_months", "emi_amount",
            "start_date", "end_date",
            "payment_account", "payment_account_name",
            "is_active", "metadata", "notes", "progress_pct",
            "closure_reason", "closed_at", "closure_notes",
            "created_at", "updated_at",
        ]

    def get_payment_account_name(self, obj):
        return obj.payment_account.name if obj.payment_account else None

    def get_progress_pct(self, obj):
        if obj.original_amount > 0:
            paid = obj.original_amount - obj.current_balance
            return round(float(paid / obj.original_amount * 100), 1)
        return 0


class LiabilityPaymentSerializer(serializers.ModelSerializer):
    class Meta:
        model = LiabilityPayment
        fields = [
            "id", "amount", "principal_amount", "interest_amount",
            "date", "notes", "ledger_transaction", "created_at",
        ]


class RecordPaymentSerializer(serializers.Serializer):
    amount = serializers.DecimalField(max_digits=15, decimal_places=2, min_value=Decimal("0.01"))
    date = serializers.DateField()
    principal_amount = serializers.DecimalField(
        max_digits=15, decimal_places=2, required=False, allow_null=True,
    )
    interest_amount = serializers.DecimalField(
        max_digits=15, decimal_places=2, required=False, allow_null=True,
    )
    notes = serializers.CharField(max_length=500, required=False, default="")


class CloseLiabilitySerializer(serializers.Serializer):
    closure_reason = serializers.CharField(max_length=30)
    closure_notes = serializers.CharField(required=False, default="", allow_blank=True)
    settlement_amount = serializers.DecimalField(max_digits=15, decimal_places=2, required=False, allow_null=True)
    cancel_recurring = serializers.BooleanField(default=True)
    foreclosure_charges = serializers.DictField(required=False, allow_null=True)

    def validate_closure_reason(self, value):
        from apps.core.metadata_schemas import get_closure_reasons
        liability = self.context.get("liability")
        if liability:
            valid = get_closure_reasons("liability", liability.liability_type)
            if value not in valid:
                raise serializers.ValidationError(f"Invalid closure reason '{value}' for {liability.liability_type}. Valid: {valid}")
        return value


class RestructureLiabilitySerializer(serializers.Serializer):
    emi_amount = serializers.DecimalField(max_digits=15, decimal_places=2, required=False, allow_null=True)
    interest_rate = serializers.DecimalField(max_digits=6, decimal_places=2, required=False, allow_null=True)
    tenure_months = serializers.IntegerField(required=False, allow_null=True)
    top_up_amount = serializers.DecimalField(max_digits=15, decimal_places=2, required=False, allow_null=True)
    effective_date = serializers.DateField(required=False, allow_null=True)
    balance_transfer = serializers.DictField(required=False, allow_null=True)

    def validate(self, data):
        # effective_date and balance_transfer alone don't count as restructure changes
        # unless balance_transfer has actual content
        change_fields = {k: v for k, v in data.items() if k not in ('effective_date', 'balance_transfer')}
        has_regular_changes = any(v is not None for v in change_fields.values())
        has_balance_transfer = data.get('balance_transfer') is not None and bool(data['balance_transfer'])
        if not has_regular_changes and not has_balance_transfer:
            raise serializers.ValidationError("At least one field must be provided.")
        return data


class CCStatementSerializer(serializers.ModelSerializer):
    class Meta:
        model = CCStatement
        fields = [
            "id", "statement_date", "due_date", "total_due", "minimum_due",
            "emi_component", "regular_component", "amount_paid", "status",
            "created_at",
        ]


class CCPaymentSerializer(serializers.Serializer):
    amount = serializers.DecimalField(max_digits=15, decimal_places=2, min_value=Decimal("0.01"))
    date = serializers.DateField()
    statement_id = serializers.UUIDField(required=False, allow_null=True)
    payment_type = serializers.ChoiceField(choices=["full", "minimum", "custom"], default="full")
    notes = serializers.CharField(max_length=500, required=False, default="")


class CreateCCEMISerializer(serializers.Serializer):
    purchase_description = serializers.CharField(max_length=200)
    amount = serializers.DecimalField(max_digits=15, decimal_places=2, min_value=Decimal("0.01"))
    tenure_months = serializers.IntegerField(min_value=1, max_value=60)
    interest_rate = serializers.DecimalField(max_digits=5, decimal_places=2, required=False, default=Decimal("0"))
    processing_fee = serializers.DecimalField(max_digits=15, decimal_places=2, required=False, default=Decimal("0"))
