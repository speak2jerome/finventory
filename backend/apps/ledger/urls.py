"""Ledger/Transaction URL patterns."""
from django.urls import path

from apps.ledger.views import (
    TransactionDetailView,
    TransactionListCreateView,
    TransactionSummaryView,
    TransactionVoidView,
)

urlpatterns = [
    path("", TransactionListCreateView.as_view(), name="transaction-list-create"),
    path("summary/", TransactionSummaryView.as_view(), name="transaction-summary"),
    path("<uuid:pk>/", TransactionDetailView.as_view(), name="transaction-detail"),
    path("<uuid:pk>/void/", TransactionVoidView.as_view(), name="transaction-void"),
]
