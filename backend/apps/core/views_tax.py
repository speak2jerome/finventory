"""Tax calculation API views."""
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, AllowAny
from .tax_service import TaxService


class TaxSlabsView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        fy = int(request.query_params.get("fy", 2025))
        regime = request.query_params.get("regime", "new")
        svc = TaxService(fy, regime)
        return Response({
            "financial_year": fy,
            "regime": regime,
            "slabs": svc.get_slabs(),
            "standard_deduction": svc.regime_config.get("standard_deduction", 0),
            "rebate_limit": svc.regime_config.get("rebate_limit", 0),
        })


class IncomeTaxCalculateView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        gross = float(request.data.get("gross_income", 0))
        regime = request.data.get("regime", "new")
        fy = int(request.data.get("financial_year", 2025))
        deductions = request.data.get("deductions", {})

        svc = TaxService(fy, regime)
        result = svc.calculate_income_tax(gross, deductions)
        return Response(result)


class SalaryBreakdownView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        components = request.data.get("salary_components", {})
        regime = request.data.get("regime", "new")
        fy = int(request.data.get("financial_year", 2025))

        svc = TaxService(fy, regime)
        result = svc.calculate_salary_tax(components)
        return Response(result)


class RegimeComparisonView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        gross = float(request.data.get("gross_income", 0))
        fy = int(request.data.get("financial_year", 2025))
        deductions = request.data.get("deductions", {})

        svc = TaxService(fy)
        result = svc.compare_regimes(gross, deductions)
        return Response(result)


class TaxSimulateImpactView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        gross = float(request.data.get("gross_income", 0))
        fy = int(request.data.get("financial_year", 2025))
        current_deductions = request.data.get("current_deductions", {})
        proposed_deductions = request.data.get("proposed_deductions", {})

        svc = TaxService(fy, "old")
        current = svc.calculate_income_tax(gross, current_deductions)
        proposed = svc.calculate_income_tax(gross, proposed_deductions)

        return Response({
            "current": current,
            "proposed": proposed,
            "tax_saved": round(current["total_tax"] - proposed["total_tax"], 2),
        })
