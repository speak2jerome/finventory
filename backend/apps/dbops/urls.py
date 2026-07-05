"""URL patterns for the dbops admin endpoints."""
from django.urls import path

from apps.dbops.views import (
    BackupCreateView,
    BackupDetailView,
    BackupDownloadView,
    BackupListView,
    BackupRestoreView,
    BackupScheduleView,
)

urlpatterns = [
    path("schedule/", BackupScheduleView.as_view(), name="dbops-schedule"),
    path("backups/", BackupListView.as_view(), name="dbops-backup-list"),
    path("backups/create/", BackupCreateView.as_view(), name="dbops-backup-create"),
    path("backups/<uuid:pk>/", BackupDetailView.as_view(), name="dbops-backup-detail"),
    path(
        "backups/<uuid:pk>/restore/",
        BackupRestoreView.as_view(),
        name="dbops-backup-restore",
    ),
    path(
        "backups/<uuid:pk>/download/",
        BackupDownloadView.as_view(),
        name="dbops-backup-download",
    ),
]
