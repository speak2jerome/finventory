"""Shared utility functions."""
from decimal import Decimal, ROUND_HALF_UP


def round_money(value: Decimal) -> Decimal:
    """Round a monetary value to 2 decimal places."""
    return value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def get_client_ip(request):
    """Get real client IP, handling reverse proxies."""
    x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
    if x_forwarded_for:
        return x_forwarded_for.split(',')[0].strip()
    return request.META.get('REMOTE_ADDR')
