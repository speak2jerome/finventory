"""Investment URL patterns."""
from django.urls import path

from apps.investments.views import (
    HoldingBuyView,
    HoldingCalculationsView,
    HoldingCloseView,
    HoldingDetailView,
    HoldingDividendView,
    HoldingListCreateView,
    HoldingRestructureView,
    HoldingSellView,
    HoldingTransactionsView,
    InvestmentGoalSeekScenariosView,
    InvestmentGoalSeekView,
    InvestmentScheduleView,
    InvestmentSimulateView,
    PortfolioSummaryView,
)

urlpatterns = [
    path("holdings/", HoldingListCreateView.as_view(), name="holding-list-create"),
    path("holdings/<uuid:pk>/", HoldingDetailView.as_view(), name="holding-detail"),
    path("holdings/<uuid:pk>/buy/", HoldingBuyView.as_view(), name="holding-buy"),
    path("holdings/<uuid:pk>/sell/", HoldingSellView.as_view(), name="holding-sell"),
    path("holdings/<uuid:pk>/dividend/", HoldingDividendView.as_view(), name="holding-dividend"),
    path("holdings/<uuid:pk>/transactions/", HoldingTransactionsView.as_view(), name="holding-transactions"),
    path("holdings/<uuid:pk>/close/", HoldingCloseView.as_view(), name="holding-close"),
    path("holdings/<uuid:pk>/restructure/", HoldingRestructureView.as_view(), name="holding-restructure"),
    path("holdings/<uuid:pk>/calculations/", HoldingCalculationsView.as_view(), name="holding-calculations"),
    path("holdings/<uuid:pk>/goal-seek/scenarios/", InvestmentGoalSeekScenariosView.as_view(), name="holding-goal-seek-scenarios"),
    path("holdings/<uuid:pk>/goal-seek/", InvestmentGoalSeekView.as_view(), name="holding-goal-seek"),
    path("holdings/<uuid:pk>/investment-schedule/", InvestmentScheduleView.as_view(), name="investment-schedule"),
    path("holdings/<uuid:pk>/simulate/", InvestmentSimulateView.as_view(), name="investment-simulate"),
    path("portfolio-summary/", PortfolioSummaryView.as_view(), name="portfolio-summary"),
]
