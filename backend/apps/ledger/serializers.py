"""Transaction serializers."""
from decimal import Decimal

from rest_framework import serializers

from apps.ledger.models import Transaction


class TransactionCreateSerializer(serializers.Serializer):
    account_id = serializers.UUIDField()
    transaction_type = serializers.ChoiceField(
        choices=[
            ("income", "Income"),
            ("expense", "Expense"),
            ("transfer", "Transfer"),
        ]
    )
    amount = serializers.DecimalField(max_digits=15, decimal_places=2, min_value=Decimal("0.01"))
    date = serializers.DateField()
    description = serializers.CharField(max_length=500)
    notes = serializers.CharField(required=False, default="", allow_blank=True)
    category_id = serializers.UUIDField(required=False, allow_null=True)
    to_account_id = serializers.UUIDField(required=False, allow_null=True)
    reference_number = serializers.CharField(
        required=False, max_length=100, default="", allow_blank=True
    )

    def validate(self, data):
        tx_type = data.get("transaction_type")
        to_account_id = data.get("to_account_id")

        if tx_type == "transfer" and not to_account_id:
            raise serializers.ValidationError(
                {"to_account_id": "Transfer requires a destination account."}
            )
        if tx_type != "transfer" and to_account_id:
            raise serializers.ValidationError(
                {"to_account_id": f"to_account_id is not allowed for '{tx_type}' transactions."}
            )
        return data


class TransactionDetailSerializer(serializers.ModelSerializer):
    account_name = serializers.CharField(source="account.name", read_only=True)
    to_account_name = serializers.SerializerMethodField()
    category_name = serializers.SerializerMethodField()

    class Meta:
        model = Transaction
        fields = [
            "id", "transaction_type", "status", "amount", "currency",
            "date", "description", "notes",
            "account", "account_name",
            "to_account", "to_account_name",
            "category", "category_name",
            "recurring_instance", "investment_holding", "liability",
            "reference_number",
            "created_at", "updated_at",
        ]

    def get_to_account_name(self, obj):
        return obj.to_account.name if obj.to_account else None

    def get_category_name(self, obj):
        return obj.category.name if obj.category else None


class TransactionListSerializer(serializers.ModelSerializer):
    account_name = serializers.CharField(source="account.name", read_only=True)
    category_name = serializers.SerializerMethodField()

    class Meta:
        model = Transaction
        fields = [
            "id", "transaction_type", "status", "amount", "currency",
            "date", "description",
            "account", "account_name",
            "category", "category_name",
        ]

    def get_category_name(self, obj):
        return obj.category.name if obj.category else None


class VoidTransactionSerializer(serializers.Serializer):
    reason = serializers.CharField(max_length=500, required=False, default="")
