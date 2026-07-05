"""Goal views."""
from rest_framework import generics, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.core.mixins import OwnerQuerySetMixin
from apps.core.permissions import IsOwner
from apps.goals.models import Goal, GoalContribution
from apps.goals.serializers import (
    AddContributionSerializer,
    CreateGoalFromSeekSerializer,
    GoalContributionSerializer,
    GoalCreateSerializer,
    GoalSerializer,
)
from apps.goals.services import GoalService


class GoalListCreateView(OwnerQuerySetMixin, generics.ListCreateAPIView):
    queryset = Goal.objects.select_related("linked_account").prefetch_related(
        "linked_liabilities", "linked_investments",
    ).all()
    permission_classes = [IsAuthenticated]

    def get_serializer_class(self):
        if self.request.method == "POST":
            return GoalCreateSerializer
        return GoalSerializer

    def perform_create(self, serializer):
        GoalService.create_goal(user=self.request.user, **serializer.validated_data)


class GoalDetailView(OwnerQuerySetMixin, generics.RetrieveUpdateDestroyAPIView):
    queryset = Goal.objects.select_related("linked_account").prefetch_related(
        "linked_liabilities", "linked_investments",
    ).all()
    permission_classes = [IsAuthenticated, IsOwner]

    def get_serializer_class(self):
        if self.request.method in ("PATCH", "PUT"):
            return GoalCreateSerializer
        return GoalSerializer

    def perform_destroy(self, instance):
        instance.soft_delete()


class GoalContributeView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        goal = Goal.objects.get(pk=pk, user=request.user)
        serializer = AddContributionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        contribution = GoalService.add_contribution(
            goal,
            amount=serializer.validated_data["amount"],
            contrib_date=serializer.validated_data["date"],
            notes=serializer.validated_data.get("notes", ""),
        )
        return Response(
            GoalContributionSerializer(contribution).data,
            status=status.HTTP_201_CREATED,
        )


class GoalContributionsView(generics.ListAPIView):
    serializer_class = GoalContributionSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return GoalContribution.objects.filter(
            goal_id=self.kwargs["pk"],
            goal__user=self.request.user,
        ).order_by("-date")


class GoalProgressView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        goal = Goal.objects.get(pk=pk, user=request.user)
        return Response(GoalService.get_goal_progress(goal))


class GoalAbandonView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        goal = Goal.objects.get(pk=pk, user=request.user)
        GoalService.abandon_goal(goal)
        return Response(GoalSerializer(goal).data)


class CreateGoalFromSeekView(APIView):
    """POST /goals/from-goal-seek/ — Create a Goal + optional RecurringRule from goal-seek results."""
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = CreateGoalFromSeekSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        from django.db import transaction as db_transaction
        from apps.goals.models import Goal
        from apps.core.enums import GoalStatus, RecurrenceFrequency, RecurringCategory, TransactionType

        with db_transaction.atomic():
            # Create goal
            goal = Goal.objects.create(
                user=request.user,
                name=data["goal_name"],
                goal_type=data.get("goal_type", "custom"),
                target_amount=data.get("target_amount") or 0,
                target_date=data.get("target_date"),
                status=GoalStatus.ACTIVE,
                metadata={"source": "goal_seek", "scenario": data["scenario"]},
            )

            # Link to instrument
            if data["instrument_type"] == "investment":
                from apps.investments.models import InvestmentHolding
                holding = InvestmentHolding.objects.get(pk=data["instrument_id"], user=request.user)
                goal.linked_investments.add(holding)
                linked_investment = holding
                linked_liability = None
            else:
                from apps.liabilities.models import Liability
                liability = Liability.objects.get(pk=data["instrument_id"], user=request.user)
                goal.linked_liabilities.add(liability)
                linked_investment = None
                linked_liability = liability

            # Create recurring rule if requested
            recurring_rule = None
            if data.get("create_recurring") and data.get("recurring_amount"):
                from apps.recurring.services import RecurringService
                from apps.accounts.models import Account
                from datetime import date

                account = None
                if data.get("recurring_account"):
                    account = Account.objects.get(pk=data["recurring_account"], user=request.user)
                else:
                    account = Account.objects.filter(user=request.user).first()

                if account:
                    recurring_rule = RecurringService.create_rule(
                        user=request.user,
                        name=f"Goal: {data['goal_name']}",
                        transaction_type=TransactionType.EXPENSE,
                        amount=data["recurring_amount"],
                        account=account,
                        frequency=data.get("recurring_frequency", RecurrenceFrequency.MONTHLY),
                        start_date=date.today(),
                        recurring_category=RecurringCategory.OTHER,
                        linked_investment=linked_investment,
                        linked_liability=linked_liability,
                        linked_goal=goal,
                        metadata={"source": "goal_seek", "scenario": data["scenario"]},
                    )

        from apps.goals.serializers import GoalSerializer
        result = GoalSerializer(goal).data
        if recurring_rule:
            result["recurring_rule_id"] = str(recurring_rule.id)
            result["recurring_rule_name"] = recurring_rule.name

        return Response(result, status=status.HTTP_201_CREATED)
