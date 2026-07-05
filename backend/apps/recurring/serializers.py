"""Recurring serializers."""
from rest_framework import serializers

from apps.core.metadata_validators import validate_metadata
from apps.recurring.models import RecurringInstance, RecurringRule


class RecurringRuleCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = RecurringRule
        fields = [
            "id", "name", "transaction_type", "amount", "account", "to_account",
            "category", "frequency", "start_date", "end_date",
            "recurring_category", "linked_investment", "linked_liability", "linked_goal",
            "auto_post", "description_template", "metadata",
        ]
        read_only_fields = ["id"]

    def validate(self, data):
        request = self.context.get("request")
        user = getattr(request, "user", None) if request else None

        if user is not None:
            # Account ownership
            for field in ("account", "to_account"):
                obj = data.get(field)
                if obj and obj.user_id != user.id:
                    raise serializers.ValidationError(
                        {field: "Does not belong to this user."}
                    )

            # Category: user-scoped or system category OK; reject other users'
            category = data.get("category")
            if category and category.user_id is not None and category.user_id != user.id:
                raise serializers.ValidationError(
                    {"category": "Does not belong to this user."}
                )

            # Linked instruments (each may be None)
            for field in ("linked_investment", "linked_liability", "linked_goal"):
                obj = data.get(field)
                if obj and obj.user_id != user.id:
                    raise serializers.ValidationError(
                        {field: "Does not belong to this user."}
                    )

        recurring_category = data.get("recurring_category", "other")
        metadata = data.get("metadata", {})
        if recurring_category and metadata:
            data["metadata"] = validate_metadata("recurring", recurring_category, metadata)
        return data


class RecurringRuleSerializer(serializers.ModelSerializer):
    account_name = serializers.CharField(source="account.name", read_only=True)
    category_name = serializers.SerializerMethodField()
    linked_investment_name = serializers.SerializerMethodField()
    linked_liability_name = serializers.SerializerMethodField()
    linked_goal_name = serializers.SerializerMethodField()
    linked_rule_name = serializers.CharField(source="linked_rule.name", read_only=True, default=None)

    class Meta:
        model = RecurringRule
        fields = [
            "id", "name", "transaction_type", "amount",
            "account", "account_name", "to_account",
            "category", "category_name",
            "frequency", "start_date", "end_date", "next_occurrence",
            "recurring_category", "linked_investment", "linked_liability", "linked_goal",
            "linked_investment_name", "linked_liability_name", "linked_goal_name",
            "linked_rule", "linked_rule_name",
            "status", "paused_until", "auto_post", "description_template", "metadata",
            "created_at", "updated_at",
        ]
        read_only_fields = ["id", "status", "paused_until", "next_occurrence", "created_at", "updated_at"]

    def get_category_name(self, obj):
        return obj.category.name if obj.category else None

    def get_linked_investment_name(self, obj):
        return obj.linked_investment.name if obj.linked_investment else None

    def get_linked_liability_name(self, obj):
        return obj.linked_liability.name if obj.linked_liability else None

    def get_linked_goal_name(self, obj):
        return obj.linked_goal.name if obj.linked_goal else None


class RecurringInstanceSerializer(serializers.ModelSerializer):
    rule_name = serializers.CharField(source="rule.name", read_only=True)
    transaction_type = serializers.CharField(
        source="rule.transaction_type", read_only=True,
    )
    account_name = serializers.CharField(
        source="rule.account.name", read_only=True,
    )
    category_name = serializers.SerializerMethodField()
    recurring_category = serializers.CharField(
        source="rule.recurring_category", read_only=True,
    )

    class Meta:
        model = RecurringInstance
        fields = [
            "id", "rule", "rule_name", "transaction_type",
            "scheduled_date", "amount", "status",
            "account_name", "category_name", "recurring_category",
            "posted_transaction", "approved_at", "skipped_at", "skip_reason",
            "created_at",
        ]

    def get_category_name(self, obj):
        return obj.rule.category.name if obj.rule.category else None


class TaxIntegrationSerializer(serializers.Serializer):
    income_rule_id = serializers.UUIDField()
    income_type = serializers.ChoiceField(choices=[
        "salary", "pension", "freelance", "business_income",
        "rental_income", "dividend_income", "interest_income", "capital_gains",
    ])
    regime = serializers.ChoiceField(choices=["new", "old"], default="new")
    financial_year = serializers.IntegerField(default=2025, min_value=2024, max_value=2030)
    salary_components = serializers.DictField(required=False, default=dict)
    deductions = serializers.DictField(required=False, default=dict)
    tax_strategy = serializers.ChoiceField(choices=["monthly", "quarterly", "annual"], default="monthly")
    account = serializers.UUIDField(required=False, allow_null=True)
    category = serializers.UUIDField(required=False, allow_null=True)
    auto_post = serializers.BooleanField(default=False)


class ApproveInstanceSerializer(serializers.Serializer):
    amount = serializers.DecimalField(
        max_digits=15, decimal_places=2, required=False, allow_null=True,
    )


class SkipInstanceSerializer(serializers.Serializer):
    reason = serializers.CharField(max_length=300, required=False, default="")


class PauseRuleSerializer(serializers.Serializer):
    paused_until = serializers.DateField(required=False, allow_null=True)


class ResumeRuleSerializer(serializers.Serializer):
    include_current_month = serializers.BooleanField(required=False, default=False)
