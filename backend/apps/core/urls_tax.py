from django.urls import path
from .views_tax import (
    TaxSlabsView,
    IncomeTaxCalculateView,
    SalaryBreakdownView,
    RegimeComparisonView,
    TaxSimulateImpactView,
)

urlpatterns = [
    path("slabs/", TaxSlabsView.as_view(), name="tax-slabs"),
    path("calculate/", IncomeTaxCalculateView.as_view(), name="tax-calculate"),
    path("salary-breakdown/", SalaryBreakdownView.as_view(), name="salary-breakdown"),
    path("regime-comparison/", RegimeComparisonView.as_view(), name="regime-comparison"),
    path("simulate-impact/", TaxSimulateImpactView.as_view(), name="tax-simulate-impact"),
]
