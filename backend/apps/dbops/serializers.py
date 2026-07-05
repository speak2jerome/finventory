"""DRF serializers for the dbops admin endpoints."""
from __future__ import annotations

from rest_framework import serializers

from apps.dbops.models import BackupRecord, BackupSchedule


class BackupScheduleSerializer(serializers.ModelSerializer):
    """Read+write serializer for the schedule singleton."""

    class Meta:
        model = BackupSchedule
        fields = [
            "id",
            "enabled",
            "hour",
            "minute",
            "retention_days",
            "backup_directory",
            "last_run_at",
            "last_run_status",
            "last_run_error",
            "updated_at",
        ]
        read_only_fields = ["id", "last_run_at", "last_run_status", "last_run_error", "updated_at"]

    def validate_hour(self, value: int) -> int:
        if not 0 <= value <= 23:
            raise serializers.ValidationError("Hour must be between 0 and 23.")
        return value

    def validate_minute(self, value: int) -> int:
        if not 0 <= value <= 59:
            raise serializers.ValidationError("Minute must be between 0 and 59.")
        return value

    def validate_retention_days(self, value: int) -> int:
        if value < 1 or value > 365:
            raise serializers.ValidationError("Retention must be between 1 and 365 days.")
        return value


class BackupRecordSerializer(serializers.ModelSerializer):
    """Read-only listing of past backups."""

    triggered_by_user_email = serializers.SerializerMethodField()
    restored_by_user_email = serializers.SerializerMethodField()
    file_exists = serializers.BooleanField(read_only=True)

    class Meta:
        model = BackupRecord
        fields = [
            "id",
            "triggered_by",
            "triggered_by_user_email",
            "file_path",
            "file_name",
            "file_size_bytes",
            "file_exists",
            "db_engine",
            "db_name",
            "status",
            "error",
            "notes",
            "duration_ms",
            "restored_at",
            "restored_by_user_email",
            "created_at",
        ]
        read_only_fields = fields

    def get_triggered_by_user_email(self, obj) -> str | None:
        return obj.triggered_by_user.email if obj.triggered_by_user_id else None

    def get_restored_by_user_email(self, obj) -> str | None:
        return obj.restored_by_user.email if obj.restored_by_user_id else None
