"""DRF serializers for the read-only DB console."""
from __future__ import annotations

from rest_framework import serializers

from apps.db_console.models import DBConsoleQuery


class ConfirmAccessSerializer(serializers.Serializer):
    otp = serializers.RegexField(
        regex=r"^\d{6}$",
        error_messages={"invalid": "OTP must be exactly 6 digits."},
    )


class RunQuerySerializer(serializers.Serializer):
    sql = serializers.CharField(max_length=10_000)
    page = serializers.IntegerField(required=False, default=1, min_value=1)
    page_size = serializers.IntegerField(required=False, default=100, min_value=1, max_value=5000)


class QueryHistorySerializer(serializers.ModelSerializer):
    class Meta:
        model = DBConsoleQuery
        fields = [
            "id",
            "sql",
            "status",
            "error",
            "row_count",
            "duration_ms",
            "truncated",
            "executed_at",
        ]
        read_only_fields = fields
