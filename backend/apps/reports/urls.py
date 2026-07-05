"""Report URL patterns."""
from django.urls import path

from apps.reports.views import (
    CalendarEventsView,
    CashFlowView,
    CashflowDiagramView,
    IncomeByCategoryView,
    IncomeVsExpenseView,
    SpendingByCategoryView,
)

urlpatterns = [
    path("income-vs-expense/", IncomeVsExpenseView.as_view(), name="income-vs-expense"),
    path("spending-by-category/", SpendingByCategoryView.as_view(), name="spending-by-category"),
    path("income-by-category/", IncomeByCategoryView.as_view(), name="income-by-category"),
    path("cash-flow/", CashFlowView.as_view(), name="cash-flow"),
    path("cashflow-diagram/", CashflowDiagramView.as_view(), name="cashflow-diagram"),
    path("calendar-events/", CalendarEventsView.as_view(), name="calendar-events"),
]
