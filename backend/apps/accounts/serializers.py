"""Account serializers."""
from rest_framework import serializers

from apps.accounts.models import Account


class AccountCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Account
        fields = [
            "name", "account_type", "currency", "initial_balance",
            "institution_name", "account_number_last4", "notes",
        ]


class AccountDetailSerializer(serializers.ModelSerializer):
    class Meta:
        model = Account
        fields = [
            "id", "name", "account_type", "currency", "balance",
            "initial_balance", "institution_name",
            "account_number_last4", "is_active", "notes",
            "created_at", "updated_at",
        ]
        read_only_fields = ["id", "balance", "created_at", "updated_at"]


class AccountUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Account
        fields = [
            "name", "institution_name", "account_number_last4",
            "is_active", "notes",
        ]


class AccountSummarySerializer(serializers.ModelSerializer):
    """Lightweight for list views and dropdowns."""

    class Meta:
        model = Account
        fields = ["id", "name", "account_type", "currency", "balance", "is_active"]
