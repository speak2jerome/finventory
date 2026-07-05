"""Investment views."""
from django.shortcuts import get_object_or_404
from rest_framework import generics, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.core.mixins import OwnerQuerySetMixin
from apps.core.permissions import HasFeature, IsOwner
from apps.investments.models import InvestmentHolding, InvestmentTransaction
from apps.investments.serializers import (
    CloseHoldingSerializer,
    InvestmentHoldingCreateSerializer,
    InvestmentHoldingSerializer,
    InvestmentTransactionSerializer,
    RecordBuySellSerializer,
    RecordDividendSerializer,
    RestructureHoldingSerializer,
)
from apps.investments.services import InvestmentService


class HoldingListCreateView(OwnerQuerySetMixin, generics.ListCreateAPIView):
    queryset = InvestmentHolding.objects.select_related("account").all()
    permission_classes = [IsAuthenticated]

    def get_serializer_class(self):
        if self.request.method == "POST":
            return InvestmentHoldingCreateSerializer
        return InvestmentHoldingSerializer

    def get_queryset(self):
        qs = super().get_queryset()
        is_active = self.request.query_params.get("is_active")
        if is_active is not None:
            qs = qs.filter(is_active=is_active.lower() == "true")
        investment_type = self.request.query_params.get("investment_type")
        if investment_type:
            qs = qs.filter(investment_type=investment_type)
        return qs

    def perform_create(self, serializer):
        InvestmentService.create_holding(
            user=self.request.user, **serializer.validated_data,
        )


class HoldingDetailView(OwnerQuerySetMixin, generics.RetrieveUpdateDestroyAPIView):
    queryset = InvestmentHolding.objects.select_related("account").all()
    permission_classes = [IsAuthenticated, IsOwner]

    def get_serializer_class(self):
        if self.request.method in ("PATCH", "PUT"):
            return InvestmentHoldingCreateSerializer
        return InvestmentHoldingSerializer

    def perform_destroy(self, instance):
        instance.soft_delete()


class HoldingBuyView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        holding = InvestmentHolding.objects.get(pk=pk, user=request.user)
        serializer = RecordBuySellSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        inv_txn = InvestmentService.record_buy(holding, **serializer.validated_data)
        return Response(
            InvestmentTransactionSerializer(inv_txn).data,
            status=status.HTTP_201_CREATED,
        )


class HoldingSellView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        holding = InvestmentHolding.objects.get(pk=pk, user=request.user)
        serializer = RecordBuySellSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        inv_txn = InvestmentService.record_sell(holding, **serializer.validated_data)
        return Response(
            InvestmentTransactionSerializer(inv_txn).data,
            status=status.HTTP_201_CREATED,
        )


class HoldingDividendView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        holding = InvestmentHolding.objects.get(pk=pk, user=request.user)
        serializer = RecordDividendSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        inv_txn = InvestmentService.record_dividend(holding, **serializer.validated_data)
        return Response(
            InvestmentTransactionSerializer(inv_txn).data,
            status=status.HTTP_201_CREATED,
        )


class HoldingTransactionsView(generics.ListAPIView):
    serializer_class = InvestmentTransactionSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return InvestmentTransaction.objects.filter(
            holding_id=self.kwargs["pk"],
            holding__user=self.request.user,
        ).order_by("-date")


class HoldingCalculationsView(APIView):
    """Return type-specific calculations for a holding."""
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        from apps.investments.calculators import get_investment_calculations
        holding = InvestmentHolding.objects.get(pk=pk, user=request.user, is_deleted=False)
        calcs = get_investment_calculations(holding)
        return Response(calcs)


class HoldingCloseView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        holding = get_object_or_404(InvestmentHolding, pk=pk, user=request.user, is_active=True)
        serializer = CloseHoldingSerializer(data=request.data, context={"holding": holding})
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        holding = InvestmentService.close_holding(
            holding,
            reason=data["closure_reason"],
            notes=data.get("closure_notes", ""),
            settlement_amount=data.get("settlement_amount"),
            cancel_recurring=data.get("cancel_recurring", True),
        )
        return Response(InvestmentHoldingSerializer(holding).data)


class HoldingRestructureView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        holding = get_object_or_404(InvestmentHolding, pk=pk, user=request.user, is_active=True)
        serializer = RestructureHoldingSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        holding = InvestmentService.restructure_holding(holding, **serializer.validated_data)
        return Response(InvestmentHoldingSerializer(holding).data)


class InvestmentGoalSeekScenariosView(APIView):
    """GET /investments/holdings/{id}/goal-seek/scenarios/"""
    permission_classes = [IsAuthenticated, HasFeature('goal_seek')]

    def get(self, request, pk):
        holding = get_object_or_404(InvestmentHolding, pk=pk, user=request.user)
        from apps.core.goal_seek_schemas import get_scenarios_for_instrument
        scenarios = get_scenarios_for_instrument("investment", holding.investment_type)
        return Response(scenarios)


class InvestmentGoalSeekView(APIView):
    """POST /investments/holdings/{id}/goal-seek/"""
    permission_classes = [IsAuthenticated, HasFeature('goal_seek')]

    def post(self, request, pk):
        holding = get_object_or_404(InvestmentHolding, pk=pk, user=request.user)
        scenario = request.data.get("scenario")
        params = request.data.get("params", {})

        if not scenario:
            return Response({"error": "scenario is required"}, status=status.HTTP_400_BAD_REQUEST)

        from apps.core.goal_seek_schemas import INVESTMENT_GOAL_SEEK_SCENARIOS
        applicable = INVESTMENT_GOAL_SEEK_SCENARIOS.get(holding.investment_type, [])
        if scenario not in applicable:
            return Response({"error": f"Scenario '{scenario}' not applicable for {holding.investment_type}"}, status=status.HTTP_400_BAD_REQUEST)

        # Build instrument data from holding
        instrument_data = {
            "current_value": float(holding.current_value),
            "principal_amount": float(holding.principal_amount),
            "expected_return_rate": float(holding.expected_return_rate) if holding.expected_return_rate else 12,
            "recurring_amount": float(holding.recurring_amount) if holding.recurring_amount else 0,
            "metadata": holding.metadata or {},
        }
        # Merge metadata fields into instrument_data for easy access
        if holding.metadata:
            for key in ["sip_amount", "interest_rate", "deposit_amount", "financial_year_contribution",
                        "tenure_months", "compounding_frequency", "current_market_value",
                        "rental_income_monthly", "property_tax_annual", "maintenance_monthly", "purchase_price"]:
                if key in holding.metadata:
                    instrument_data[key] = holding.metadata[key]

        # Convert string params to numbers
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
        results = run_goal_seek(holding.investment_type, scenario, instrument_data, converted_params)

        if "error" in results:
            return Response({"error": results["error"]}, status=status.HTTP_400_BAD_REQUEST)

        # Build suggested goal
        from apps.core.goal_seek_schemas import GOAL_SEEK_SCENARIO_DEFS
        scenario_def = GOAL_SEEK_SCENARIO_DEFS.get(scenario, {})

        response = {
            "scenario": scenario,
            "results": results,
            "can_create_goal": scenario_def.get("can_create_goal", False),
        }

        if scenario_def.get("can_create_goal"):
            # Generate suggested goal based on scenario
            suggested_amount = results.get("monthly_sip_needed") or results.get("additional_monthly") or results.get("monthly_payment")
            response["suggested_goal"] = {
                "name": f"{scenario_def.get('label', scenario)}: {holding.name}",
                "goal_type": "custom",
            }
            if suggested_amount:
                response["suggested_recurring"] = {
                    "amount": str(round(suggested_amount, 2)),
                    "frequency": "monthly",
                }

        return Response(response)


class InvestmentScheduleView(APIView):
    permission_classes = [IsAuthenticated, HasFeature('simulation')]

    def get(self, request, pk):
        from apps.investments.models import InvestmentHolding
        holding = get_object_or_404(InvestmentHolding, pk=pk, user=request.user)

        from apps.core.schedule_engine import InvestmentScheduleEngine
        engine = InvestmentScheduleEngine(holding)
        result = engine.generate()
        return Response(result)


class InvestmentSimulateView(APIView):
    """POST /investments/holdings/{id}/simulate/ -- what-if simulation."""
    permission_classes = [IsAuthenticated, HasFeature('simulation')]

    def post(self, request, pk):
        from apps.investments.models import InvestmentHolding
        holding = get_object_or_404(InvestmentHolding, pk=pk, user=request.user)

        timeline_changes = request.data.get("timeline_changes", [])
        if not timeline_changes:
            return Response(
                {"error": "No timeline changes provided."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        from apps.core.schedule_engine import InvestmentScheduleEngine
        engine = InvestmentScheduleEngine(holding)
        result = engine.generate_simulation(timeline_changes)

        if "error" in result:
            return Response(result, status=status.HTTP_400_BAD_REQUEST)

        return Response(result)


class PortfolioSummaryView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        summary = InvestmentService.get_portfolio_summary(request.user)
        return Response(summary)
