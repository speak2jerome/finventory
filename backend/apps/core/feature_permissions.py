"""Feature-based permission checks using the DB-driven group system."""


def user_has_feature(user, feature_code: str) -> bool:
    """Check if user's group grants access to a feature."""
    if not user.is_authenticated:
        return False
    if user.is_superuser:
        return True
    group = getattr(user, 'user_group', None)
    if not group:
        return False
    # Use prefetched features if available, else query
    if hasattr(group, '_prefetched_objects_cache') and 'features' in group._prefetched_objects_cache:
        return any(f.code == feature_code and f.is_active for f in group.features.all())
    return group.features.filter(code=feature_code, is_active=True).exists()


def get_user_features(user) -> set:
    """Return all feature codes the user has access to."""
    if not user.is_authenticated:
        return set()
    if user.is_superuser:
        from apps.users.models import FeaturePermission
        return set(FeaturePermission.objects.filter(is_active=True).values_list('code', flat=True))
    group = getattr(user, 'user_group', None)
    if not group:
        return set()
    return set(group.features.filter(is_active=True).values_list('code', flat=True))
