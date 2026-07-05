"""High-level transactional email helpers.

Wraps Django's email machinery so views/services don't have to know about
templates, multipart construction, or which backend is configured. Each
helper sends one logical email (welcome, temp password, password reset)
and never raises into the calling flow — failures are logged so a Graph
outage can't break user-facing endpoints.

Templates live in ``apps/core/templates/emails/``. Each email has a
matching ``.txt`` and ``.html`` file rendered with the same context.
"""
from __future__ import annotations

import logging
from typing import Any

from django.conf import settings
from django.core.mail import EmailMultiAlternatives
from django.template.loader import render_to_string

logger = logging.getLogger(__name__)


def _frontend_url() -> str:
    """Return the **static** frontend base URL with no trailing slash.

    This is the fallback used when no HTTP request is in scope (e.g.
    a scheduled job, a management command, or a test). Routes that
    have a request available should call ``resolve_frontend_origin``
    instead so the email link uses the same domain the user is
    actually browsing from.
    """
    url = getattr(settings, "FRONTEND_BASE_URL", "") or ""
    return url.rstrip("/")


def _allowed_origins() -> list[str]:
    """Return the configured allow-list, normalised (no trailing slash)."""
    raw = getattr(settings, "FRONTEND_ALLOWED_ORIGINS", []) or []
    return [o.rstrip("/") for o in raw if o]


def _origin_from_header(value: str | None) -> str | None:
    """Strip a URL down to scheme://host[:port], no path or query.

    The Origin header is already in this form (per spec). The Referer
    header is a full URL, so we need to slice it. Returns None on any
    parse error.
    """
    if not value:
        return None
    try:
        from urllib.parse import urlparse
        parsed = urlparse(value)
        if not parsed.scheme or not parsed.netloc:
            return None
        return f"{parsed.scheme}://{parsed.netloc}".rstrip("/")
    except Exception:
        return None


def resolve_frontend_origin(request) -> str:
    """Pick the frontend origin to use when building email links.

    Resolution order (highest priority first):

    1. ``Origin`` request header — what browsers send on cross-origin
       POSTs. The most reliable signal of "where the user actually is".
    2. ``Referer`` request header — fallback for clients that don't
       send Origin (older fetch implementations, server-to-server).
    3. ``Host`` header reconstructed with ``request.scheme`` — used
       when the backend is reverse-proxied behind the same hostname
       as the frontend (so there's no cross-origin and no Origin/
       Referer header).
    4. ``settings.FRONTEND_BASE_URL`` — the static fallback.

    **Critical security control:** any candidate from steps 1-3 is
    only accepted if it appears in ``settings.FRONTEND_ALLOWED_ORIGINS``.
    Without this check, an attacker could send::

        POST /auth/password/reset/request/  HTTP/1.1
        Host: evil.com

    and our reset email would link to ``https://evil.com/reset-password?
    token=...``. The allow-list closes that hole.

    The returned URL has no trailing slash.
    """
    if request is None:
        return _frontend_url()

    allow = _allowed_origins()

    # 1. Origin header
    origin = _origin_from_header(request.META.get("HTTP_ORIGIN"))
    if origin and origin in allow:
        return origin

    # 2. Referer header
    referer_origin = _origin_from_header(request.META.get("HTTP_REFERER"))
    if referer_origin and referer_origin in allow:
        return referer_origin

    # 3. Host header reconstructed with request.scheme. This is the
    #    same-origin path: backend at ``api.finventory.zynxtech.in``
    #    proxied to frontend at ``finventory.zynxtech.in``, where the
    #    request's Host header tells us "finventory.zynxtech.in" and
    #    the scheme tells us "https".
    try:
        scheme = request.scheme or "http"
        host = request.get_host()  # honours USE_X_FORWARDED_HOST
        if host:
            host_origin = f"{scheme}://{host}".rstrip("/")
            if host_origin in allow:
                return host_origin
    except Exception:
        pass

    # 4. Static fallback
    return _frontend_url()


def _brand_context() -> dict[str, str]:
    """Return the standard branding fields injected into every email
    template: ``site_name`` ("Finventory") and ``site_owner`` ("ZynxTech").
    Templates render the tagline as "{{ site_name }} by {{ site_owner }}".
    """
    return {
        "site_name": getattr(settings, "SITE_NAME", "Finventory"),
        "site_owner": getattr(settings, "SITE_OWNER", "ZynxTech"),
    }


def _send(
    *,
    subject: str,
    template_name: str,
    context: dict[str, Any],
    recipient: str,
) -> bool:
    """Render an email from templates and send it.

    Returns True on success, False on failure. Never raises.

    Args:
        subject: Email subject line.
        template_name: Base template name (without extension). Both
            ``{template_name}.txt`` and ``{template_name}.html`` must exist
            under ``templates/emails/``.
        context: Template context shared by both .txt and .html versions.
        recipient: Single recipient email address.
    """
    if not recipient:
        logger.warning("email_service: refusing to send '%s' with empty recipient", template_name)
        return False

    try:
        text_body = render_to_string(f"emails/{template_name}.txt", context)
        html_body = render_to_string(f"emails/{template_name}.html", context)
    except Exception:
        logger.exception("email_service: template render failed for '%s'", template_name)
        return False

    try:
        message = EmailMultiAlternatives(
            subject=subject,
            body=text_body,
            from_email=settings.DEFAULT_FROM_EMAIL,
            to=[recipient],
        )
        message.attach_alternative(html_body, "text/html")
        message.send(fail_silently=False)
    except Exception:
        logger.exception(
            "email_service: send failed for template '%s' to %s",
            template_name, recipient,
        )
        return False

    logger.info("email_service: sent '%s' to %s", template_name, recipient)
    return True


# ---------------------------------------------------------------------- public

def send_welcome_email(user, *, request=None) -> bool:
    """Send a registration welcome email to a newly created user.

    Uses ``resolve_frontend_origin(request)`` so the "Sign in" link
    points back to whichever domain the user signed up on.
    """
    brand = _brand_context()
    base = resolve_frontend_origin(request)
    context = {
        "user": user,
        "first_name": user.first_name or user.email,
        "login_url": f"{base}/login" if base else None,
        **brand,
    }
    return _send(
        subject=f"Welcome to {brand['site_name']}",
        template_name="welcome",
        context=context,
        recipient=user.email,
    )


def send_temp_password_email(
    user, temp_password: str, *, source: str = "admin_reset", request=None,
) -> bool:
    """Send a temporary password to a user.

    Used for both admin-created users and admin-triggered password resets.

    Args:
        user: User instance the password belongs to.
        temp_password: The plaintext temporary password (will be sent in email).
        source: Either ``"admin_create"`` or ``"admin_reset"`` — controls the
            subject line and intro copy.
    """
    brand = _brand_context()
    site_name = brand["site_name"]
    if source == "admin_create":
        subject = f"Your {site_name} account is ready"
        intro = (
            f"An administrator has created an account for you on {site_name}. "
            "Use the temporary password below to sign in for the first time. "
            "You will be required to change it immediately after login."
        )
    else:
        subject = f"Your {site_name} password has been reset"
        intro = (
            f"An administrator has reset your {site_name} password. "
            "Use the temporary password below to sign in. You will be "
            "required to change it immediately after login."
        )

    base = resolve_frontend_origin(request)
    context = {
        "user": user,
        "first_name": user.first_name or user.email,
        "temp_password": temp_password,
        "intro": intro,
        "login_url": f"{base}/login" if base else None,
        **brand,
    }
    return _send(
        subject=subject,
        template_name="temp_password",
        context=context,
        recipient=user.email,
    )


def send_signup_otp_email(otp_record, code: str) -> bool:
    """Send a 6-digit verification code to confirm a signup email.

    Takes the ``EmailVerificationOTP`` record (so we can read first_name
    + email) plus the *plaintext* code (which the model never stores).
    """
    brand = _brand_context()
    context = {
        "first_name": otp_record.first_name or otp_record.email,
        "code": code,
        "ttl_minutes": getattr(
            type(otp_record), "OTP_TTL_MINUTES", 10,
        ),
        **brand,
    }
    return _send(
        subject=f"{brand['site_name']} verification code: {code}",
        template_name="signup_otp",
        context=context,
        recipient=otp_record.email,
    )


def send_account_locked_email(user, *, attempts: int, request=None) -> bool:
    """Email a user that their account has been locked due to too
    many failed login attempts. Tells them to use the self-service
    password reset to unlock.
    """
    brand = _brand_context()
    base = resolve_frontend_origin(request)
    context = {
        "user": user,
        "first_name": user.first_name or user.email,
        "attempts": attempts,
        "reset_url": f"{base}/forgot-password" if base else None,
        **brand,
    }
    return _send(
        subject=f"{brand['site_name']} — your account has been locked",
        template_name="account_locked",
        context=context,
        recipient=user.email,
    )


def send_new_device_login_email(
    user, *, ip: str | None, user_agent: str, request=None,
) -> bool:
    """Notify the user that their account was signed into from a
    device/IP combination we haven't seen for them before.
    """
    brand = _brand_context()
    base = resolve_frontend_origin(request)
    context = {
        "user": user,
        "first_name": user.first_name or user.email,
        "ip": ip or "unknown",
        "user_agent": user_agent or "unknown",
        "settings_url": f"{base}/settings" if base else None,
        "reset_url": f"{base}/forgot-password" if base else None,
        **brand,
    }
    return _send(
        subject=f"{brand['site_name']} — new sign-in to your account",
        template_name="new_device_login",
        context=context,
        recipient=user.email,
    )


def send_password_change_otp_email(user, code: str, ttl_minutes: int) -> bool:
    """Email a 6-digit OTP to a signed-in user who is changing their password.

    Distinct from ``send_signup_otp_email`` (which is for unauthenticated
    new accounts) and ``send_password_reset_email`` (which is the
    forgot-password magic link flow).
    """
    brand = _brand_context()
    context = {
        "user": user,
        "first_name": user.first_name or user.email,
        "code": code,
        "ttl_minutes": ttl_minutes,
        **brand,
    }
    return _send(
        subject=f"{brand['site_name']} password change code: {code}",
        template_name="password_change_otp",
        context=context,
        recipient=user.email,
    )


def send_password_reset_email(user, reset_token: str, *, request=None) -> bool:
    """Send a self-service password reset link to a user.

    The token is included as a URL parameter so the user can land
    directly on the reset confirmation page. The link is built from
    the frontend origin returned by ``resolve_frontend_origin(request)``,
    so a request that came in through ``finventory.zynxtech.in`` will
    get a link back to that domain — not whatever ``FRONTEND_BASE_URL``
    happens to be set to.

    If no request is in scope (e.g. a scheduled job), or if the
    request's Origin/Referer/Host is not in the allow-list, we fall
    back to the static ``FRONTEND_BASE_URL``.
    """
    base = resolve_frontend_origin(request)
    if base:
        reset_url = f"{base}/reset-password?token={reset_token}"
    else:
        # Last-resort fallback for environments without a frontend
        # URL configured at all — the user receives the raw token
        # and can paste it into the form.
        reset_url = None

    brand = _brand_context()
    context = {
        "user": user,
        "first_name": user.first_name or user.email,
        "reset_url": reset_url,
        "reset_token": reset_token,
        "ttl_minutes": getattr(settings, "PASSWORD_RESET_TOKEN_TTL_MINUTES", 60),
        **brand,
    }
    return _send(
        subject=f"Reset your {brand['site_name']} password",
        template_name="password_reset",
        context=context,
        recipient=user.email,
    )
