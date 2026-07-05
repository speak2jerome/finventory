"""Wealth URL patterns."""
from django.urls import path

from apps.wealth.views import (
    HealthScoreView,
    NetWorthHistoryView,
    NetWorthSnapshotView,
    NetWorthView,
    RecommendationsView,
    TaxDeductionsView,
)

urlpatterns = [
    path("net-worth/", NetWorthView.as_view(), name="net-worth"),
    path("net-worth/history/", NetWorthHistoryView.as_view(), name="net-worth-history"),
    path("net-worth/snapshot/", NetWorthSnapshotView.as_view(), name="net-worth-snapshot"),
    path("recommendations/", RecommendationsView.as_view(), name="recommendations"),
    path("health-score/", HealthScoreView.as_view(), name="health-score"),
    path("tax-deductions/", TaxDeductionsView.as_view(), name="tax-deductions"),
]
