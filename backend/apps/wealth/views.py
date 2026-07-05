"""Wealth views."""
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.core.tax_utils import get_tax_deductions
from apps.wealth.services import WealthService


class NetWorthView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        data = WealthService.compute_current_net_worth(request.user)
        return Response(data)


class NetWorthHistoryView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        months = int(request.query_params.get("months", 12))
        history = WealthService.get_net_worth_history(request.user, months=months)
        return Response(history)


class NetWorthSnapshotView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        snapshot = WealthService.take_snapshot(request.user)
        return Response({
            "date": snapshot.date.isoformat(),
            "net_worth": str(snapshot.net_worth),
        })


class RecommendationsView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        recs = WealthService.get_recommendations(request.user)
        return Response(recs)


class HealthScoreView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        score = WealthService.get_health_score(request.user)
        return Response(score)


class TaxDeductionsView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        fy = request.query_params.get("fy")
        fy = int(fy) if fy else None
        deductions = get_tax_deductions(request.user, financial_year=fy)
        return Response(deductions)
