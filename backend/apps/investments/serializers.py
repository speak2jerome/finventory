"""Investment serializers."""
from decimal import Decimal

from rest_framework import serializers

from apps.core.metadata_validators import validate_metadata
from apps.investments.models import InvestmentHolding, InvestmentTransaction


class InvestmentHoldingCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = InvestmentHolding
        fields = [
            "name", "investment_type", "account", "provider",
            "principal_amount", "current_value", "expected_return_rate",
            "currency", "start_date", "end_date",
            "is_recurring", "recurring_amount", "recurring_day",
            "metadata", "notes",
        ]

    def validate(self, data):
        investment_type = data.get("investment_type")
        metadata = data.get("metadata", {})
        if investment_type and metadata:
            data["metadata"] = validate_metadata("investment", investment_type, metadata)
        return data


class InvestmentHoldingSerializer(serializers.ModelSerializer):
    account_name = serializers.CharField(source="account.name", read_only=True)
    gain_loss = serializers.SerializerMethodField()

    class Meta:
        model = InvestmentHolding
        fields = [
            "id", "name", "investment_type", "account", "account_name",
            "provider", "principal_amount", "current_value",
            "expected_return_rate", "currency",
            "start_date", "end_date", "is_active",
            "is_recurring", "recurring_amount", "recurring_day",
            "metadata", "notes", "gain_loss",
            "closure_reason", "closed_at", "closure_notes",
            "created_at", "updated_at",
        ]

    def get_gain_loss(self, obj):
        return str(obj.current_value - obj.principal_amount)


class InvestmentTransactionSerializer(serializers.ModelSerializer):
    class Meta:
        model = InvestmentTransaction
        fields = [
            "id", "action", "amount", "units", "price_per_unit",
            "date", "fees", "notes", "ledger_transaction", "created_at",
        ]


class RecordBuySellSerializer(serializers.Serializer):
    amount = serializers.DecimalField(max_digits=15, decimal_places=2, min_value=Decimal("0.01"))
    date = serializers.DateField()
    units = serializers.DecimalField(
        max_digits=15, decimal_places=6, required=False, allow_null=True,
    )
    price_per_unit = serializers.DecimalField(
        max_digits=15, decimal_places=2, required=False, allow_null=True,
    )
    fees = serializers.DecimalField(
        max_digits=10, decimal_places=2, required=False, default=0,
    )
    notes = serializers.CharField(max_length=500, required=False, default="")


class RecordDividendSerializer(serializers.Serializer):
    amount = serializers.DecimalField(max_digits=15, decimal_places=2, min_value=Decimal("0.01"))
    date = serializers.DateField()
    notes = serializers.CharField(max_length=500, required=False, default="")


class CloseHoldingSerializer(serializers.Serializer):
    closure_reason = serializers.CharField(max_length=30)
    closure_notes = serializers.CharField(required=False, default="", allow_blank=True)
    settlement_amount = serializers.DecimalField(max_digits=15, decimal_places=2, required=False, allow_null=True)
    cancel_recurring = serializers.BooleanField(default=True)

    def validate_closure_reason(self, value):
        from apps.core.metadata_schemas import get_closure_reasons
        holding = self.context.get("holding")
        if holding:
            valid = get_closure_reasons("investment", holding.investment_type)
            if value not in valid:
                raise serializers.ValidationError(f"Invalid closure reason '{value}' for {holding.investment_type}. Valid: {valid}")
        return value


class RestructureHoldingSerializer(serializers.Serializer):
    recurring_amount = serializers.DecimalField(max_digits=15, decimal_places=2, required=False, allow_null=True)
    expected_return_rate = serializers.DecimalField(max_digits=6, decimal_places=2, required=False, allow_null=True)
    end_date = serializers.DateField(required=False, allow_null=True)
    tenure_months = serializers.IntegerField(required=False, allow_null=True, min_value=1)
    frequency = serializers.ChoiceField(choices=['monthly', 'quarterly', 'semi_annual', 'annual'], required=False, allow_null=True)
    step_up_pct = serializers.DecimalField(max_digits=5, decimal_places=2, required=False, allow_null=True, min_value=0, max_value=100)
    effective_date = serializers.DateField(required=False, allow_null=True)

    def validate(self, data):
        # effective_date is metadata, not a restructure change itself
        change_fields = {k: v for k, v in data.items() if k != 'effective_date'}
        if not any(v is not None for v in change_fields.values()):
            raise serializers.ValidationError("At least one field must be provided.")
        return data
