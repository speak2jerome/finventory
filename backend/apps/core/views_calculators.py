"""Standalone calculator API views — no authentication required."""
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import AllowAny

from apps.core.serializers_calculators import (
    FDMaturitySerializer,
    SIPProjectionSerializer,
    RDMaturitySerializer,
    PPFProjectionSerializer,
    BondYTMSerializer,
    AmortizationSerializer,
    PrepaymentImpactSerializer,
    CCPayoffSerializer,
    RetirementCorpusSerializer,
    FutureCostSerializer,
    MonthlySavingsSerializer,
)


class FDMaturityView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = FDMaturitySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        d = serializer.validated_data

        metadata = {
            "deposit_amount": float(d["deposit_amount"]),
            "interest_rate": float(d["interest_rate"]),
            "tenure_months": d["tenure_months"],
            "compounding_frequency": d["compounding_frequency"],
            "is_cumulative": d["is_cumulative"],
        }

        from apps.investments.calculators import calculate_fd_maturity
        result = calculate_fd_maturity(metadata)
        return Response(result)


class SIPProjectionView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = SIPProjectionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        d = serializer.validated_data

        metadata = {
            "sip_amount": float(d["sip_amount"]),
            "total_installments": d["total_installments"],
            "completed_installments": d.get("completed_installments", 0) or 0,
            "step_up_pct": float(d.get("step_up_pct", 0)),
        }

        from apps.investments.calculators import calculate_sip_projection
        result = calculate_sip_projection(metadata)
        return Response(result)


class RDMaturityView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = RDMaturitySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        d = serializer.validated_data

        metadata = {
            "monthly_deposit": float(d["monthly_deposit"]),
            "interest_rate": float(d["interest_rate"]),
            "tenure_months": d["tenure_months"],
        }

        from apps.investments.calculators import calculate_rd_maturity
        result = calculate_rd_maturity(metadata)
        return Response(result)


class PPFProjectionView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = PPFProjectionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        d = serializer.validated_data

        from decimal import Decimal
        current_balance = Decimal(str(d.get("current_balance", 0)))

        metadata = {
            "interest_rate": float(d.get("interest_rate", 7.1)),
            "financial_year_contribution": float(d["annual_contribution"]),
            "year_of_opening": d.get("year_of_opening"),
            "extension_blocks": d.get("extension_blocks", 0) or 0,
        }

        from apps.investments.calculators import calculate_ppf_projection
        result = calculate_ppf_projection(metadata, current_balance)
        return Response(result)


class BondYTMView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = BondYTMSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        d = serializer.validated_data

        metadata = {
            "face_value": float(d["face_value"]),
            "coupon_rate": float(d["coupon_rate"]),
            "purchase_price": float(d["purchase_price"]),
            "maturity_date": str(d["maturity_date"]),
            "units": d.get("units", 1) or 1,
            "coupon_frequency": d.get("coupon_frequency", "semi_annual"),
        }

        from apps.investments.calculators import calculate_bond_ytm
        result = calculate_bond_ytm(metadata)
        return Response(result)


class AmortizationView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = AmortizationSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        d = serializer.validated_data

        principal = float(d["principal"])
        annual_rate = float(d["annual_rate"])
        tenure_months = d["tenure_months"]
        emi = float(d["emi"]) if d.get("emi") else None

        from apps.liabilities.calculators import generate_amortization_schedule
        schedule = generate_amortization_schedule(principal, annual_rate, tenure_months, emi)

        if not schedule:
            return Response({})

        # Compute EMI from first entry and summary
        computed_emi = schedule[0]["emi"] if schedule else 0
        total_interest = schedule[-1]["cumulative_interest"] if schedule else 0
        total_payment = round(sum(r["emi"] for r in schedule), 2)

        return Response({
            "emi": computed_emi,
            "total_interest": total_interest,
            "total_payment": total_payment,
            "total_months": len(schedule),
            "schedule": schedule[:24],  # Return first 24 months
        })


class PrepaymentImpactView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = PrepaymentImpactSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        d = serializer.validated_data

        from apps.liabilities.calculators import calculate_prepayment_impact
        result = calculate_prepayment_impact(
            current_balance=float(d["current_balance"]),
            annual_rate=float(d["annual_rate"]),
            remaining_months=d["remaining_months"],
            emi=float(d["emi"]),
            prepay_amount=float(d["prepay_amount"]),
            strategy=d.get("strategy", "reduce_tenure"),
        )
        return Response(result)


class CCPayoffView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = CCPayoffSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        d = serializer.validated_data

        from apps.liabilities.calculators import calculate_credit_card_payoff
        result = calculate_credit_card_payoff(
            balance=float(d["balance"]),
            monthly_rate_pct=float(d["monthly_rate_pct"]),
            min_payment_pct=float(d.get("min_payment_pct", 5)),
        )
        return Response(result)


class RetirementCorpusView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = RetirementCorpusSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        d = serializer.validated_data

        metadata = {
            "current_age": d["current_age"],
            "target_age": d["target_age"],
            "desired_monthly_income": float(d["desired_monthly_income"]),
            "expected_inflation": float(d.get("expected_inflation", 6)),
            "expected_return_pre": float(d.get("expected_return_pre", 12)),
            "expected_return_post": float(d.get("expected_return_post", 8)),
            "life_expectancy": d.get("life_expectancy", 85),
            "existing_retirement_corpus": float(d.get("existing_retirement_corpus", 0)),
        }

        from apps.goals.calculators import calculate_retirement_corpus
        result = calculate_retirement_corpus(metadata)
        return Response(result)


class FutureCostView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = FutureCostSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        d = serializer.validated_data

        from apps.goals.calculators import calculate_future_cost
        result = calculate_future_cost(
            current_cost=float(d["current_cost"]),
            inflation_rate=float(d["inflation_rate"]),
            years=d["years"],
        )
        return Response(result)


class MonthlySavingsView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = MonthlySavingsSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        d = serializer.validated_data

        from apps.goals.calculators import calculate_monthly_savings_needed
        result = calculate_monthly_savings_needed(
            target=float(d["target_amount"]),
            current=float(d.get("current_savings", 0)),
            months=d["months"],
            expected_annual_return=float(d.get("expected_annual_return", 0)),
        )
        return Response(result)
