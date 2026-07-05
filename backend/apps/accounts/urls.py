"""Account URL patterns."""
from django.urls import path

from apps.accounts.views import (
    AccountDetailView,
    AccountListCreateView,
    AccountRecalculateView,
)

urlpatterns = [
    path("", AccountListCreateView.as_view(), name="account-list-create"),
    path("<uuid:pk>/", AccountDetailView.as_view(), name="account-detail"),
    path("<uuid:pk>/recalculate/", AccountRecalculateView.as_view(), name="account-recalculate"),
]
