"""Audit views."""
from rest_framework import generics, serializers
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.audit.models import AuditLog
from apps.audit.services import AuditService
from apps.core.permissions import IsAdmin


class AuditLogSerializer(serializers.ModelSerializer):
    user_email = serializers.SerializerMethodField()

    class Meta:
        model = AuditLog
        fields = [
            "id", "user", "user_email", "action",
            "entity_type", "entity_id",
            "changes", "metadata",
            "ip_address", "created_at",
        ]

    def get_user_email(self, obj):
        return obj.user.email if obj.user else None


class AuditLogListView(generics.ListAPIView):
    """GET /api/v1/audit/ — admin only."""

    queryset = AuditLog.objects.select_related("user").all()
    serializer_class = AuditLogSerializer
    permission_classes = [IsAuthenticated, IsAdmin]

    def filter_queryset(self, queryset):
        queryset = super().filter_queryset(queryset)
        params = self.request.query_params
        if params.get("user_id"):
            queryset = queryset.filter(user_id=params["user_id"])
        if params.get("action"):
            queryset = queryset.filter(action=params["action"])
        if params.get("entity_type"):
            queryset = queryset.filter(entity_type=params["entity_type"])
        return queryset


class MyActivityView(generics.ListAPIView):
    """GET /api/v1/audit/my-activity/"""

    serializer_class = AuditLogSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        days = int(self.request.query_params.get("days", 30))
        return AuditService.get_user_activity(self.request.user, days=days)


class EntityAuditLogView(generics.ListAPIView):
    permission_classes = [IsAuthenticated, IsAdmin]
    serializer_class = AuditLogSerializer
    pagination_class = None

    def get_queryset(self):
        return AuditLog.objects.filter(
            entity_type=self.kwargs["entity_type"],
            entity_id=self.kwargs["entity_id"],
        ).select_related("user").order_by("-created_at")[:50]
