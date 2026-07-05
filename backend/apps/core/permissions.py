"""Custom permission classes."""
from rest_framework.permissions import BasePermission, SAFE_METHODS

from apps.core.enums import UserRole


class IsOwner(BasePermission):
    """Object-level: user owns the object via .user FK."""

    def has_object_permission(self, request, view, obj):
        return obj.user == request.user


def _is_admin_user(user) -> bool:
    """Return True if the user has any admin signal.

    Checks the three independent admin markers so no one can bypass by
    setting only one: `role == ADMIN`, `is_superuser`, or
    `user_group.slug == 'admin'`.
    """
    if not user or not user.is_authenticated:
        return False
    if user.is_superuser:
        return True
    if getattr(user, "role", None) == UserRole.ADMIN:
        return True
    group = getattr(user, "user_group", None)
    if group is not None and getattr(group, "slug", None) == "admin":
        return True
    return False


class IsAdmin(BasePermission):
    """Only admin role users (role=admin, is_superuser, or group=admin)."""

    def has_permission(self, request, view):
        return _is_admin_user(request.user)


class IsAdminOrOwner(BasePermission):
    """Admin can access anything; standard users only their own."""

    def has_object_permission(self, request, view, obj):
        if _is_admin_user(request.user):
            return True
        return obj.user == request.user


class IsAdminOrReadOnly(BasePermission):
    """Admin gets full access; others read-only."""

    def has_permission(self, request, view):
        if request.method in SAFE_METHODS:
            return True
        return _is_admin_user(request.user)


from apps.core.feature_permissions import user_has_feature


def HasFeature(feature_code):
    """Factory that returns a permission class checking a specific feature."""
    class _FeaturePerm(BasePermission):
        message = f"Feature '{feature_code}' is not available with your current plan."

        def has_permission(self, request, view):
            return user_has_feature(request.user, feature_code)

    _FeaturePerm.__name__ = f'HasFeature_{feature_code}'
    _FeaturePerm.__qualname__ = f'HasFeature_{feature_code}'
    return _FeaturePerm
