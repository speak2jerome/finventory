"""Audit URL patterns."""
from django.urls import path

from apps.audit.views import AuditLogListView, EntityAuditLogView, MyActivityView

urlpatterns = [
    path("", AuditLogListView.as_view(), name="audit-log-list"),
    path("my-activity/", MyActivityView.as_view(), name="my-activity"),
    path("entity/<str:entity_type>/<uuid:entity_id>/", EntityAuditLogView.as_view(), name="audit-entity"),
]
