"""Audit logging service."""
from apps.audit.models import AuditLog
from apps.core.utils import get_client_ip


class AuditService:
    @staticmethod
    def log(user, action, entity_type, entity_id,
            changes=None, request=None, metadata=None):
        ip_address = None
        user_agent = ""
        if request:
            ip_address = get_client_ip(request)
            user_agent = request.META.get("HTTP_USER_AGENT", "")[:500]

        return AuditLog.objects.create(
            user=user,
            action=action,
            entity_type=entity_type,
            entity_id=entity_id,
            changes=changes or {},
            ip_address=ip_address,
            user_agent=user_agent,
            metadata=metadata or {},
        )

    @staticmethod
    def get_entity_history(entity_type, entity_id):
        return AuditLog.objects.filter(
            entity_type=entity_type, entity_id=entity_id,
        ).order_by("-created_at")

    @staticmethod
    def get_user_activity(user, days=30):
        from datetime import timedelta
        from django.utils import timezone
        cutoff = timezone.now() - timedelta(days=days)
        return AuditLog.objects.filter(
            user=user, created_at__gte=cutoff,
        ).order_by("-created_at")
