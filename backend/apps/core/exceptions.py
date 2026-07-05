"""Custom exception handler for DRF."""
from rest_framework.views import exception_handler


def custom_exception_handler(exc, context):
    """Wrap DRF's default handler with a consistent error envelope.

    The wrapper guarantees every error response has ``error: True``
    and ``status_code: <int>`` so the frontend has a single shape to
    match against.

    When the original ``response.data`` is a dict that already has a
    ``detail`` key, ALL OTHER KEYS in that dict are also propagated
    to the top level. This is what lets views raise structured
    errors like::

        raise PermissionDenied({
            "detail": "Account locked",
            "code": "account_locked",
            "remaining_attempts": 0,
        })

    and have ``code`` and ``remaining_attempts`` survive the journey
    out to the frontend instead of being silently dropped.
    """
    response = exception_handler(exc, context)

    if response is not None:
        data = {
            "error": True,
            "status_code": response.status_code,
        }
        if isinstance(response.data, dict):
            if "detail" in response.data:
                # Pull "detail" out and keep every sibling key. This
                # is the path used by views that raise structured
                # errors with ``code``, ``remaining_attempts`` etc.
                for k, v in response.data.items():
                    data[k] = v
            else:
                # No top-level "detail" — surface the original dict
                # under "errors" (e.g. validation errors keyed by
                # field name from a serializer).
                data["detail"] = response.data
                data["errors"] = response.data
        elif isinstance(response.data, list):
            data["errors"] = response.data
        else:
            data["detail"] = str(response.data)
        response.data = data

    return response
