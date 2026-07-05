"""Middleware for password policy enforcement."""
import json
from datetime import timedelta

from django.conf import settings
from django.http import JsonResponse
from django.utils import timezone


# Paths that are always allowed even when password change is required
EXEMPT_PATHS = {
    "/api/v1/users/me/change-password/",
    "/api/v1/auth/token/refresh/",
}


class PasswordPolicyMiddleware:
    """Enforce password change on first login and after expiry."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if request.user and request.user.is_authenticated:
            # Skip for exempt paths
            if request.path in EXEMPT_PATHS:
                return self.get_response(request)

            user = request.user

            # Check if forced password change is needed
            if user.must_change_password:
                return JsonResponse(
                    {"error": "must_change_password", "message": "Password change required."},
                    status=403,
                )

            # Check password expiry
            expiry_days = getattr(settings, "PASSWORD_EXPIRY_DAYS", 180)
            if user.password_changed_at:
                expiry_date = user.password_changed_at + timedelta(days=expiry_days)
                if timezone.now() > expiry_date and not user.must_change_password:
                    user.must_change_password = True
                    user.save(update_fields=["must_change_password", "updated_at"])
                    return JsonResponse(
                        {"error": "password_expired", "message": "Your password has expired. Please set a new password."},
                        status=403,
                    )

        return self.get_response(request)
