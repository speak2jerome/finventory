"""Recurring views."""
from django.shortcuts import get_object_or_404
from rest_framework import generics, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.core.enums import RecurringStatus
from apps.core.mixins import OwnerQuerySetMixin
from apps.core.permissions import IsAdmin, IsOwner
from apps.recurring.models import RecurringInstance, RecurringRule
from apps.recurring.serializers import (
    ApproveInstanceSerializer,
    PauseRuleSerializer,
    RecurringInstanceSerializer,
    RecurringRuleCreateSerializer,
    RecurringRuleSerializer,
    ResumeRuleSerializer,
    SkipInstanceSerializer,
    TaxIntegrationSerializer,
)
from apps.recurring.services import RecurringService


class RecurringRuleListCreateView(OwnerQuerySetMixin, generics.ListCreateAPIView):
    """GET /api/v1/recurring/ — list; POST — create."""

    queryset = RecurringRule.objects.select_related("account", "category", "linked_investment", "linked_liability").all()
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        qs = super().get_queryset()
        linked_investment = self.request.query_params.get("linked_investment")
        if linked_investment:
            qs = qs.filter(linked_investment_id=linked_investment)
        linked_liability = self.request.query_params.get("linked_liability")
        if linked_liability:
            qs = qs.filter(linked_liability_id=linked_liability)
        return qs

    def get_serializer_class(self):
        if self.request.method == "POST":
            return RecurringRuleCreateSerializer
        return RecurringRuleSerializer

    def perform_create(self, serializer):
        RecurringService.create_rule(
            user=self.request.user,
            **serializer.validated_data,
        )


class RecurringRuleDetailView(OwnerQuerySetMixin, generics.RetrieveUpdateAPIView):
    """GET/PATCH /api/v1/recurring/{id}/"""

    queryset = RecurringRule.objects.select_related("account", "category", "linked_investment", "linked_liability").all()
    permission_classes = [IsAuthenticated, IsOwner]
    serializer_class = RecurringRuleSerializer


class RecurringRulePauseView(APIView):
    """POST /api/v1/recurring/{id}/pause/"""

    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        rule = get_object_or_404(RecurringRule, pk=pk, user=request.user, status=RecurringStatus.ACTIVE)
        serializer = PauseRuleSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        rule = RecurringService.pause_rule(rule, paused_until=serializer.validated_data.get("paused_until"))
        return Response(RecurringRuleSerializer(rule).data)


class RecurringRuleResumeView(APIView):
    """POST /api/v1/recurring/{id}/resume/"""

    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        rule = get_object_or_404(RecurringRule, pk=pk, user=request.user, status=RecurringStatus.PAUSED)
        serializer = ResumeRuleSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        rule = RecurringService.resume_rule(rule, include_current_month=serializer.validated_data.get("include_current_month", False))
        return Response(RecurringRuleSerializer(rule).data)


class RecurringRuleCancelView(APIView):
    """POST /api/v1/recurring/{id}/cancel/"""

    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        rule = RecurringRule.objects.get(pk=pk, user=request.user)
        RecurringService.cancel_rule(rule)
        return Response(RecurringRuleSerializer(rule).data)


class RecurringInstanceListView(generics.ListAPIView):
    """GET /api/v1/recurring/{rule_id}/instances/"""

    serializer_class = RecurringInstanceSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return RecurringInstance.objects.filter(
            rule_id=self.kwargs["rule_id"],
            rule__user=self.request.user,
        ).select_related("rule", "rule__account", "rule__category")


class UpcomingInstancesView(generics.ListAPIView):
    """GET /api/v1/recurring/instances/upcoming/"""

    serializer_class = RecurringInstanceSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return RecurringInstance.objects.filter(
            rule__user=self.request.user,
            status="pending_approval",
        ).select_related(
            "rule", "rule__account", "rule__category",
        ).order_by("scheduled_date")


class ApproveInstanceView(APIView):
    """POST /api/v1/recurring/instances/{id}/approve/"""

    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        instance = RecurringInstance.objects.select_related(
            "rule", "rule__account", "rule__category",
        ).get(pk=pk, rule__user=request.user)

        serializer = ApproveInstanceSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            txn = RecurringService.approve_instance(
                instance,
                override_amount=serializer.validated_data.get("amount"),
            )
        except ValueError as e:
            return Response(
                {"detail": str(e)}, status=status.HTTP_400_BAD_REQUEST,
            )
        return Response(RecurringInstanceSerializer(instance).data)


class SkipInstanceView(APIView):
    """POST /api/v1/recurring/instances/{id}/skip/"""

    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        instance = RecurringInstance.objects.get(
            pk=pk, rule__user=request.user,
        )
        serializer = SkipInstanceSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            RecurringService.skip_instance(
                instance, reason=serializer.validated_data.get("reason", ""),
            )
        except ValueError as e:
            return Response(
                {"detail": str(e)}, status=status.HTTP_400_BAD_REQUEST,
            )
        return Response(RecurringInstanceSerializer(instance).data)


class TaxIntegratedIncomeView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = TaxIntegrationSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        # Load income rule
        rule = get_object_or_404(
            RecurringRule, pk=data["income_rule_id"], user=request.user
        )

        # Calculate tax
        from apps.core.tax_service import TaxService
        svc = TaxService(data["financial_year"], data["regime"])

        annual_income = float(rule.amount) * 12
        tax_result = svc.calculate_income_type_tax(
            data["income_type"],
            annual_income,
            rule.metadata,
            data.get("deductions"),
        )

        # Calculate payment schedule
        schedule = svc.calculate_advance_tax_schedule(
            tax_result["total_tax"],
            tax_result.get("tds_already_paid", 0),
            data["tax_strategy"],
            data["financial_year"],
        )

        # Create tax payment rule
        account_id = data.get("account") or rule.account_id
        tax_rule = RecurringService.create_tax_payment_rule(
            request.user, rule, tax_result, schedule,
            account_id, data.get("category"), data["auto_post"],
        )

        response = {
            "tax_result": tax_result,
            "schedule": schedule,
            "income_rule_id": str(rule.id),
        }
        if tax_rule:
            response["tax_payment_rule"] = RecurringRuleSerializer(tax_rule).data

        return Response(response, status=status.HTTP_201_CREATED)


class GenerateRecurringView(APIView):
    """POST /api/v1/recurring/generate/ — admin manual trigger."""

    permission_classes = [IsAuthenticated, IsAdmin]

    def post(self, request):
        count = RecurringService.generate_instances()
        return Response({"generated": count})
