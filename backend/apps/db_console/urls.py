"""URL patterns for the read-only DB console admin endpoints."""
from django.urls import path

from apps.db_console.views import (
    ConfirmAccessView,
    QueryHistoryView,
    RequestAccessView,
    RevokeAccessView,
    RunQueryView,
    SchemaView,
)

urlpatterns = [
    path("request-access/", RequestAccessView.as_view(), name="db-console-request-access"),
    path("confirm-access/", ConfirmAccessView.as_view(), name="db-console-confirm-access"),
    path("revoke/", RevokeAccessView.as_view(), name="db-console-revoke"),
    path("schema/", SchemaView.as_view(), name="db-console-schema"),
    path("query/", RunQueryView.as_view(), name="db-console-query"),
    path("history/", QueryHistoryView.as_view(), name="db-console-history"),
]
