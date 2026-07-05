"""Shared validators."""
from django.core.exceptions import ValidationError


def validate_positive_amount(value):
    """Ensure amount is strictly positive."""
    if value <= 0:
        raise ValidationError("Amount must be positive.")
