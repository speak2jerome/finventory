"""Goal serializers."""
from decimal import Decimal

from rest_framework import serializers

from apps.core.metadata_validators import validate_metadata
from apps.goals.models import Goal, GoalContribution


class GoalCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Goal
        fields = [
            "name", "goal_type", "target_amount", "currency", "target_date",
            "linked_account", "linked_liabilities", "linked_investments",
            "icon", "color", "metadata", "notes",
        ]

    def _user(self):
        request = self.context.get("request")
        return getattr(request, "user", None) if request else None

    def validate_linked_account(self, value):
        user = self._user()
        if value and user and value.user_id != user.id:
            raise serializers.ValidationError(
                "Cannot link to another user's account."
            )
        return value

    def validate_linked_liabilities(self, value):
        user = self._user()
        if not user:
            return value
        for liability in value:
            if liability.user_id != user.id:
                raise serializers.ValidationError(
                    "Cannot link to another user's liability."
                )
        return value

    def validate_linked_investments(self, value):
        user = self._user()
        if not user:
            return value
        for holding in value:
            if holding.user_id != user.id:
                raise serializers.ValidationError(
                    "Cannot link to another user's investment."
                )
        return value

    def validate(self, data):
        goal_type = data.get("goal_type", "custom")
        metadata = data.get("metadata", {})
        if goal_type and metadata:
            data["metadata"] = validate_metadata("goal", goal_type, metadata)
        return data


class GoalSerializer(serializers.ModelSerializer):
    progress_pct = serializers.SerializerMethodField()

    class Meta:
        model = Goal
        fields = [
            "id", "name", "goal_type", "target_amount", "current_amount", "currency",
            "target_date", "status", "linked_account", "linked_liabilities", "linked_investments",
            "icon", "color", "metadata", "notes", "progress_pct",
            "created_at", "updated_at",
        ]

    def get_progress_pct(self, obj):
        if obj.target_amount > 0:
            return round(float(obj.current_amount / obj.target_amount * 100), 1)
        return 0


class GoalContributionSerializer(serializers.ModelSerializer):
    class Meta:
        model = GoalContribution
        fields = ["id", "amount", "date", "notes", "ledger_transaction", "created_at"]


class AddContributionSerializer(serializers.Serializer):
    amount = serializers.DecimalField(max_digits=15, decimal_places=2, min_value=Decimal("0.01"))
    date = serializers.DateField()
    notes = serializers.CharField(max_length=300, required=False, default="")


class CreateGoalFromSeekSerializer(serializers.Serializer):
    instrument_type = serializers.ChoiceField(choices=["investment", "liability"])
    instrument_id = serializers.UUIDField()
    scenario = serializers.CharField(max_length=50)
    goal_name = serializers.CharField(max_length=200)
    goal_type = serializers.CharField(max_length=20, default="custom")
    target_amount = serializers.DecimalField(max_digits=15, decimal_places=2, required=False, allow_null=True)
    target_date = serializers.DateField(required=False, allow_null=True)
    create_recurring = serializers.BooleanField(default=False)
    recurring_amount = serializers.DecimalField(max_digits=15, decimal_places=2, required=False, allow_null=True)
    recurring_frequency = serializers.CharField(max_length=15, default="monthly")
    recurring_account = serializers.UUIDField(required=False, allow_null=True)
