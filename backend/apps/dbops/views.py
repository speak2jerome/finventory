"""Admin endpoints for managing the daily backup schedule and backup history."""
from __future__ import annotations

import os

from django.http import FileResponse, Http404
from rest_framework import status
from rest_framework.exceptions import NotFound
from rest_framework.generics import GenericAPIView, ListAPIView
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.core.permissions import IsAdmin
from apps.dbops.models import BackupRecord, BackupSchedule
from apps.dbops.serializers import (
    BackupRecordSerializer,
    BackupScheduleSerializer,
)
from apps.dbops.services import BackupError, BackupService


class BackupScheduleView(GenericAPIView):
    """``GET/PATCH /api/v1/admin/dbops/schedule/`` — read or update the singleton."""

    permission_classes = [IsAuthenticated, IsAdmin]
    serializer_class = BackupScheduleSerializer

    def get(self, request):
        schedule = BackupSchedule.ensure()
        return Response(BackupScheduleSerializer(schedule).data)

    def patch(self, request):
        schedule = BackupSchedule.ensure()
        serializer = BackupScheduleSerializer(schedule, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()

        # Re-arm the in-process scheduler so the new time takes effect
        # immediately, without requiring a Django restart.
        try:
            from apps.dbops.scheduler import reload_schedule
            reload_schedule()
        except Exception:
            pass  # never fail the API call over a scheduler hiccup

        return Response(BackupScheduleSerializer(schedule).data)


class BackupListView(ListAPIView):
    """``GET /api/v1/admin/dbops/backups/`` — list past backup attempts."""

    permission_classes = [IsAuthenticated, IsAdmin]
    serializer_class = BackupRecordSerializer
    pagination_class = None  # tiny dataset, return everything

    def get_queryset(self):
        return BackupRecord.objects.all()


class BackupCreateView(APIView):
    """``POST /api/v1/admin/dbops/backups/`` — trigger a manual backup now."""

    permission_classes = [IsAuthenticated, IsAdmin]

    def post(self, request):
        notes = (request.data.get("notes") or "").strip()[:512]
        try:
            record = BackupService.create_backup(
                triggered_by=BackupRecord.TRIGGER_MANUAL,
                triggered_by_user=request.user,
                notes=notes,
            )
        except BackupError as exc:
            return Response(
                {"detail": str(exc)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )
        return Response(
            BackupRecordSerializer(record).data,
            status=status.HTTP_201_CREATED,
        )


def _get_backup_or_404(pk) -> BackupRecord:
    try:
        return BackupRecord.objects.get(pk=pk)
    except BackupRecord.DoesNotExist as exc:
        raise NotFound("Backup not found.") from exc


class BackupDetailView(APIView):
    """``DELETE /api/v1/admin/dbops/backups/{id}/`` — delete file + row."""

    permission_classes = [IsAuthenticated, IsAdmin]

    def delete(self, request, pk):
        record = _get_backup_or_404(pk)
        BackupService.delete_backup(record)
        return Response(status=status.HTTP_204_NO_CONTENT)


class BackupRestoreView(APIView):
    """``POST /api/v1/admin/dbops/backups/{id}/restore/`` — restore from backup."""

    permission_classes = [IsAuthenticated, IsAdmin]

    def post(self, request, pk):
        record = _get_backup_or_404(pk)
        try:
            BackupService.restore_backup(record, restored_by_user=request.user)
        except BackupError as exc:
            return Response(
                {"detail": str(exc)},
                status=status.HTTP_400_BAD_REQUEST,
            )
        return Response(
            {
                "detail": (
                    "Database restored successfully. Active sessions may need "
                    "to sign in again if the user table changed."
                ),
            },
            status=status.HTTP_200_OK,
        )


class BackupDownloadView(APIView):
    """``GET /api/v1/admin/dbops/backups/{id}/download/`` — stream the file."""

    permission_classes = [IsAuthenticated, IsAdmin]

    def get(self, request, pk):
        record = _get_backup_or_404(pk)
        if not record.file_exists:
            raise Http404("Backup file is missing on disk.")
        return FileResponse(
            open(record.file_path, "rb"),
            as_attachment=True,
            filename=os.path.basename(record.file_path),
        )
