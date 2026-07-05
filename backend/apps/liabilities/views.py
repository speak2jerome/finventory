"""Liability views."""
from decimal import Decimal

from django.shortcuts import get_object_or_404
from rest_framework import generics, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.core.mixins import OwnerQuerySetMixin
from apps.core.permissions import HasFeature, IsOwner
from apps.liabilities.models import Liability, LiabilityPayment
from apps.liabilities.serializers import (
    CCPaymentSerializer,
    CCStatementSerializer,
    CloseLiabilitySerializer,
    CreateCCEMISerializer,
    LiabilityCreateSerializer,
    LiabilityPaymentSerializer,
    LiabilitySerializer,
    RecordPaymentSerializer,
    RestructureLiabilitySerializer,
)
from apps.liabilities.services import LiabilityService


class LiabilityListCreateView(OwnerQuerySetMixin, generics.ListCreateAPIView):
    queryset = Liability.objects.select_related("payment_account").all()
    permission_classes = [IsAuthenticated]

    def get_serializer_class(self):
        if self.request.method == "POST":
            return LiabilityCreateSerializer
        return LiabilitySerializer

    def get_queryset(self):
        qs = super().get_queryset()
        is_active = self.request.query_params.get("is_active")
        if is_active is not None:
            qs = qs.filter(is_active=is_active.lower() == "true")
        liability_type = self.request.query_params.get("liability_type")
        if liability_type:
            qs = qs.filter(liability_type=liability_type)
        return qs

    def perform_create(self, serializer):
        LiabilityService.create_liability(
            user=self.request.user, **serializer.validated_data,
        )


class LiabilityDetailView(OwnerQuerySetMixin, generics.RetrieveUpdateDestroyAPIView):
    queryset = Liability.objects.select_related("payment_account").all()
    permission_classes = [IsAuthenticated, IsOwner]

    def get_serializer_class(self):
        if self.request.method in ("PATCH", "PUT"):
            return LiabilityCreateSerializer
        return LiabilitySerializer

    def perform_destroy(self, instance):
        instance.soft_delete()


class LiabilityPaymentRecordView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        liability = Liability.objects.get(pk=pk, user=request.user)
        serializer = RecordPaymentSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        payment = LiabilityService.record_payment(
            liability, **serializer.validated_data,
        )
        return Response(
            LiabilityPaymentSerializer(payment).data,
            status=status.HTTP_201_CREATED,
        )


class LiabilityPaymentsListView(generics.ListAPIView):
    serializer_class = LiabilityPaymentSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return LiabilityPayment.objects.filter(
            liability_id=self.kwargs["pk"],
            liability__user=self.request.user,
        ).order_by("-date")


class LiabilityPayoffProjectionView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        liability = Liability.objects.get(pk=pk, user=request.user)
        projection = LiabilityService.get_payoff_projection(liability)
        return Response(projection)


class LiabilityCalculationsView(APIView):
    """Return type-specific calculations for a liability."""
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        from apps.liabilities.calculators import get_liability_calculations
        liability = Liability.objects.get(pk=pk, user=request.user, is_deleted=False)
        calcs = get_liability_calculations(liability)
        return Response(calcs)


class LiabilityForeclosureChargesView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        liability = get_object_or_404(Liability, pk=pk, user=request.user, is_active=True)
        from apps.liabilities.calculators import calculate_foreclosure_charges
        charges = calculate_foreclosure_charges(liability)
        return Response(charges)


class LiabilityCloseView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        liability = get_object_or_404(Liability, pk=pk, user=request.user, is_active=True)
        serializer = CloseLiabilitySerializer(data=request.data, context={"liability": liability})
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        liability = LiabilityService.close_liability(
            liability,
            reason=data["closure_reason"],
            notes=data.get("closure_notes", ""),
            settlement_amount=data.get("settlement_amount"),
            cancel_recurring=data.get("cancel_recurring", True),
            foreclosure_charges=data.get("foreclosure_charges"),
        )
        return Response(LiabilitySerializer(liability).data)


class LiabilityRestructureView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        liability = get_object_or_404(Liability, pk=pk, user=request.user, is_active=True)
        serializer = RestructureLiabilitySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        liability = LiabilityService.restructure_liability(liability, **serializer.validated_data)
        return Response(LiabilitySerializer(liability).data)


class LiabilityGoalSeekScenariosView(APIView):
    """GET /liabilities/{id}/goal-seek/scenarios/"""
    permission_classes = [IsAuthenticated, HasFeature('goal_seek')]

    def get(self, request, pk):
        liability = get_object_or_404(Liability, pk=pk, user=request.user)
        from apps.core.goal_seek_schemas import get_scenarios_for_instrument
        scenarios = get_scenarios_for_instrument("liability", liability.liability_type)
        return Response(scenarios)


class LiabilityGoalSeekView(APIView):
    """POST /liabilities/{id}/goal-seek/"""
    permission_classes = [IsAuthenticated, HasFeature('goal_seek')]

    def post(self, request, pk):
        liability = get_object_or_404(Liability, pk=pk, user=request.user)
        scenario = request.data.get("scenario")
        params = request.data.get("params", {})

        if not scenario:
            return Response({"error": "scenario is required"}, status=status.HTTP_400_BAD_REQUEST)

        from apps.core.goal_seek_schemas import LIABILITY_GOAL_SEEK_SCENARIOS
        applicable = LIABILITY_GOAL_SEEK_SCENARIOS.get(liability.liability_type, [])
        if scenario not in applicable:
            return Response({"error": f"Scenario '{scenario}' not applicable for {liability.liability_type}"}, status=status.HTTP_400_BAD_REQUEST)

        # Calculate remaining months
        remaining_months = 0
        if liability.tenure_months and liability.start_date:
            from datetime import date
            from dateutil.relativedelta import relativedelta
            end_date = liability.start_date + relativedelta(months=liability.tenure_months)
            remaining = (end_date.year - date.today().year) * 12 + (end_date.month - date.today().month)
            remaining_months = max(0, remaining)

        instrument_data = {
            "current_balance": float(liability.current_balance),
            "interest_rate": float(liability.interest_rate),
            "emi_amount": float(liability.emi_amount) if liability.emi_amount else 0,
            "remaining_months": remaining_months,
            "original_amount": float(liability.original_amount),
            "metadata": liability.metadata or {},
        }

        converted_params = {}
        for k, v in params.items():
            if isinstance(v, str):
                try:
                    converted_params[k] = float(v)
                except ValueError:
                    converted_params[k] = v
            else:
                converted_params[k] = v

        from apps.core.goal_seek import run_goal_seek
        results = run_goal_seek(liability.liability_type, scenario, instrument_data, converted_params)

        if "error" in results:
            return Response({"error": results["error"]}, status=status.HTTP_400_BAD_REQUEST)

        from apps.core.goal_seek_schemas import GOAL_SEEK_SCENARIO_DEFS
        scenario_def = GOAL_SEEK_SCENARIO_DEFS.get(scenario, {})

        response = {
            "scenario": scenario,
            "results": results,
            "can_create_goal": scenario_def.get("can_create_goal", False),
        }

        if scenario_def.get("can_create_goal"):
            suggested_amount = results.get("additional_monthly") or results.get("new_emi") or results.get("monthly_payment") or results.get("extra_amount")
            response["suggested_goal"] = {
                "name": f"{scenario_def.get('label', scenario)}: {liability.name}",
                "goal_type": "debt_freedom",
            }
            if suggested_amount:
                response["suggested_recurring"] = {
                    "amount": str(round(suggested_amount, 2)),
                    "frequency": "monthly",
                }

        return Response(response)


class CCStatementListView(APIView):
    """GET /liabilities/{id}/cc-statements/"""
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        liability = get_object_or_404(Liability, pk=pk, user=request.user)
        from apps.liabilities.models import CCStatement
        statements = CCStatement.objects.filter(liability=liability).order_by("-statement_date")
        serializer = CCStatementSerializer(statements, many=True)
        return Response(serializer.data)


class CCStatementGenerateView(APIView):
    """POST /liabilities/{id}/cc-statements/generate/"""
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        liability = get_object_or_404(Liability, pk=pk, user=request.user, liability_type="credit_card", is_active=True)
        statement = LiabilityService.generate_cc_statement(liability)
        serializer = CCStatementSerializer(statement)
        return Response(serializer.data, status=status.HTTP_201_CREATED)


class CCPaymentView(APIView):
    """POST /liabilities/{id}/cc-payment/"""
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        liability = get_object_or_404(Liability, pk=pk, user=request.user, liability_type="credit_card", is_active=True)
        serializer = CCPaymentSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        payment = LiabilityService.record_cc_payment(
            liability,
            amount=data["amount"],
            pay_date=data["date"],
            statement_id=data.get("statement_id"),
            notes=data.get("notes", ""),
        )
        return Response(LiabilityPaymentSerializer(payment).data, status=status.HTTP_201_CREATED)


class CCEMIListView(APIView):
    """GET /liabilities/{id}/cc-emis/"""
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        liability = get_object_or_404(Liability, pk=pk, user=request.user, liability_type="credit_card")
        emis = liability.cc_emis.filter(is_deleted=False).order_by("-created_at")
        serializer = LiabilitySerializer(emis, many=True)
        return Response(serializer.data)


class CCEMICreateView(APIView):
    """POST /liabilities/{id}/cc-emis/create/"""
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        liability = get_object_or_404(Liability, pk=pk, user=request.user, liability_type="credit_card", is_active=True)
        serializer = CreateCCEMISerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        emi = LiabilityService.create_cc_emi(
            parent_cc=liability,
            purchase_description=data["purchase_description"],
            amount=data["amount"],
            tenure_months=data["tenure_months"],
            interest_rate=data.get("interest_rate", Decimal("0")),
            processing_fee=data.get("processing_fee", Decimal("0")),
        )
        return Response(LiabilitySerializer(emi).data, status=status.HTTP_201_CREATED)


class RepaymentScheduleView(APIView):
    permission_classes = [IsAuthenticated, HasFeature('simulation')]

    def get(self, request, pk):
        from apps.liabilities.models import Liability
        liability = get_object_or_404(Liability, pk=pk, user=request.user)
        if liability.liability_type in ('credit_card', 'bnpl', 'informal', 'other'):
            return Response({"schedule": [], "summary": {"note": "Schedule not applicable for this liability type."}, "reconciliation": None})

        if not liability.emi_amount or not liability.interest_rate or not liability.tenure_months:
            return Response({"schedule": [], "summary": {"note": "Missing EMI, interest rate, or tenure."}, "reconciliation": None})

        from apps.core.schedule_engine import LiabilityScheduleEngine
        engine = LiabilityScheduleEngine(liability)

        overrides = {}
        for key in ('custom_emi', 'custom_rate', 'extra_monthly'):
            val = request.query_params.get(key)
            if val:
                overrides[key] = float(val)

        # Parse lump_sum_prepayments from comma-separated format: date1:amount1,date2:amount2
        ls_param = request.query_params.get('lump_sums')
        if ls_param:
            prepayments = []
            for entry in ls_param.split(','):
                parts = entry.strip().split(':')
                if len(parts) == 2:
                    prepayments.append({'date': parts[0], 'amount': float(parts[1])})
            if prepayments:
                overrides['lump_sum_prepayments'] = prepayments

        result = engine.generate(overrides=overrides or None)
        return Response(result)


class LiabilitySimulateView(APIView):
    """POST /liabilities/{id}/simulate/ -- what-if simulation."""
    permission_classes = [IsAuthenticated, HasFeature('simulation')]

    def post(self, request, pk):
        from apps.liabilities.models import Liability
        liability = get_object_or_404(Liability, pk=pk, user=request.user)
        if liability.liability_type in ('credit_card', 'bnpl', 'informal', 'other'):
            return Response(
                {"error": "Simulation not available for this liability type."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        timeline_changes = request.data.get("timeline_changes", [])
        if not timeline_changes:
            return Response(
                {"error": "No timeline changes provided."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        from apps.core.schedule_engine import LiabilityScheduleEngine
        engine = LiabilityScheduleEngine(liability)
        result = engine.generate_simulation(timeline_changes)
        return Response(result)


class DebtSummaryView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        summary = LiabilityService.get_debt_summary(request.user)
        return Response(summary)
