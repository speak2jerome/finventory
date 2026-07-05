"""Reusable view mixins."""


class OwnerQuerySetMixin:
    """Auto-filters queryset to objects owned by request.user.
    Always filters by user — admin bypass removed for security.
    Admin portal views use their own unfiltered querysets."""

    def get_queryset(self):
        qs = super().get_queryset()
        return qs.filter(user=self.request.user)
