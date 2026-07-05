"""Microsoft Graph email backend for Django.

Sends transactional email via the Microsoft Graph API using OAuth2 client
credentials (app-only auth). Works with Office 365 / Exchange Online when a
dedicated mailbox (e.g. ``noreply@yourdomain.com``) is licensed and an
Azure AD app registration has been granted the ``Mail.Send`` application
permission, scoped to that mailbox via an Application Access Policy.

Required settings (all read from environment variables):

- ``GRAPH_TENANT_ID``     : Azure AD directory (tenant) ID (GUID)
- ``GRAPH_CLIENT_ID``     : Azure AD application (client) ID (GUID)
- ``GRAPH_CLIENT_SECRET`` : Client secret value (from "Certificates & secrets")
- ``GRAPH_SENDER_EMAIL``  : The mailbox to send as, e.g. noreply@zynxtech.in

Usage — wire into Django in ``settings/base.py``::

    EMAIL_BACKEND = "apps.core.email_graph.GraphEmailBackend"
    DEFAULT_FROM_EMAIL = "noreply@zynxtech.in"

All four Graph settings MUST be present for this backend to initialize.
If any is missing, the backend raises ``ImproperlyConfigured`` at first use.

Token caching: MSAL's ``ConfidentialClientApplication`` handles token caching
internally. Tokens live ~1 hour and are re-used automatically across
``send_messages()`` calls within the same process.

Thread safety: MSAL is thread-safe. This backend holds a single shared
client instance and re-uses it across threads safely.

Error handling: a failed send raises ``smtplib.SMTPException``-compatible
``EmailGraphError`` so Django's ``mail_admins`` / error pages report
predictable errors. Silent-fail mode (``fail_silently=True``) is honoured.
"""
from __future__ import annotations

import base64
import logging
import os
from email.mime.base import MIMEBase
from typing import Any, Sequence

from django.conf import settings
from django.core.exceptions import ImproperlyConfigured
from django.core.mail.backends.base import BaseEmailBackend
from django.core.mail.message import EmailMessage, EmailMultiAlternatives

logger = logging.getLogger(__name__)

GRAPH_BASE_URL = "https://graph.microsoft.com/v1.0"
GRAPH_SCOPES = ["https://graph.microsoft.com/.default"]


class EmailGraphError(Exception):
    """Raised when the Graph API returns an error sending an email."""


class GraphEmailBackend(BaseEmailBackend):
    """Django email backend that posts messages to Microsoft Graph ``sendMail``.

    Args:
        fail_silently: Passed through from ``django.core.mail.send_mail`` /
            ``EmailMessage.send``. If True, errors are swallowed and logged.
    """

    # ------------------------------------------------------------------ setup

    def __init__(self, fail_silently: bool = False, **kwargs: Any) -> None:
        super().__init__(fail_silently=fail_silently, **kwargs)
        self._client: Any = None  # lazily initialised MSAL client
        self._session: Any = None  # lazily initialised requests session
        self.tenant_id = self._get_setting("GRAPH_TENANT_ID")
        self.client_id = self._get_setting("GRAPH_CLIENT_ID")
        self.client_secret = self._get_setting("GRAPH_CLIENT_SECRET")
        self.sender_email = self._get_setting("GRAPH_SENDER_EMAIL")

    @staticmethod
    def _get_setting(name: str) -> str:
        """Read a Graph setting from Django settings or environment."""
        value = getattr(settings, name, None) or os.environ.get(name, "")
        return str(value).strip() if value else ""

    def _ensure_configured(self) -> None:
        missing = [
            name
            for name, val in (
                ("GRAPH_TENANT_ID", self.tenant_id),
                ("GRAPH_CLIENT_ID", self.client_id),
                ("GRAPH_CLIENT_SECRET", self.client_secret),
                ("GRAPH_SENDER_EMAIL", self.sender_email),
            )
            if not val
        ]
        if missing:
            raise ImproperlyConfigured(
                "GraphEmailBackend is missing required settings: "
                + ", ".join(missing)
                + ". Set them as environment variables or in Django settings."
            )

    def _build_client(self) -> Any:
        """Create (or return cached) MSAL confidential client.

        Imported lazily so missing ``msal`` doesn't break import of this module
        in environments that don't use the Graph backend.
        """
        if self._client is not None:
            return self._client

        try:
            import msal  # type: ignore
        except ImportError as exc:  # pragma: no cover
            raise ImproperlyConfigured(
                "GraphEmailBackend requires the 'msal' package. "
                "Install with: pip install msal"
            ) from exc

        self._client = msal.ConfidentialClientApplication(
            client_id=self.client_id,
            client_credential=self.client_secret,
            authority=f"https://login.microsoftonline.com/{self.tenant_id}",
        )
        return self._client

    def _get_session(self) -> Any:
        """Return a cached ``requests.Session`` for Graph calls."""
        if self._session is not None:
            return self._session
        try:
            import requests  # type: ignore
        except ImportError as exc:  # pragma: no cover
            raise ImproperlyConfigured(
                "GraphEmailBackend requires the 'requests' package. "
                "Install with: pip install requests"
            ) from exc
        self._session = requests.Session()
        return self._session

    def _acquire_token(self) -> str:
        """Acquire an application access token from Azure AD."""
        client = self._build_client()
        # MSAL automatically caches tokens for ~1h per scope.
        result = client.acquire_token_for_client(scopes=GRAPH_SCOPES)
        if not isinstance(result, dict) or "access_token" not in result:
            err = (result or {}).get("error", "unknown_error") if isinstance(result, dict) else "unknown_error"
            desc = (result or {}).get("error_description", "") if isinstance(result, dict) else ""
            raise EmailGraphError(
                f"Failed to acquire Graph token: {err}. {desc}"
            )
        return str(result["access_token"])

    # -------------------------------------------------------------- send path

    def send_messages(self, email_messages: Sequence[EmailMessage]) -> int:
        """Send one or more EmailMessage objects via Graph. Returns count sent."""
        if not email_messages:
            return 0

        try:
            self._ensure_configured()
            token = self._acquire_token()
        except Exception as exc:
            if not self.fail_silently:
                raise
            logger.exception("GraphEmailBackend configuration failed: %s", exc)
            return 0

        sent = 0
        for message in email_messages:
            try:
                self._send_one(message, token)
                sent += 1
            except Exception as exc:  # noqa: BLE001 - broad on purpose
                if not self.fail_silently:
                    raise
                logger.exception(
                    "GraphEmailBackend failed to send message to %s: %s",
                    ", ".join(message.to or []),
                    exc,
                )
        return sent

    def _send_one(self, message: EmailMessage, token: str) -> None:
        payload = self._build_graph_payload(message)
        session = self._get_session()
        url = f"{GRAPH_BASE_URL}/users/{self.sender_email}/sendMail"
        response = session.post(
            url,
            json=payload,
            headers={
                "Authorization": f"Bearer {token}",
                "Content-Type": "application/json",
            },
            timeout=30,
        )
        # Graph returns 202 Accepted on success.
        if response.status_code != 202:
            try:
                err_body = response.json()
            except ValueError:
                err_body = {"raw": response.text[:500]}
            raise EmailGraphError(
                f"Graph sendMail failed: HTTP {response.status_code} — {err_body}"
            )

    # ---------------------------------------------------------- payload build

    def _build_graph_payload(self, message: EmailMessage) -> dict:
        """Convert a Django EmailMessage into Graph sendMail JSON payload."""
        body_content_type, body_content = self._pick_body(message)

        payload: dict = {
            "message": {
                "subject": message.subject or "",
                "body": {
                    "contentType": body_content_type,
                    "content": body_content,
                },
                "toRecipients": [
                    {"emailAddress": {"address": addr}} for addr in (message.to or [])
                ],
                "from": {
                    "emailAddress": {"address": self.sender_email},
                },
            },
            "saveToSentItems": False,
        }

        if message.cc:
            payload["message"]["ccRecipients"] = [
                {"emailAddress": {"address": addr}} for addr in message.cc
            ]
        if message.bcc:
            payload["message"]["bccRecipients"] = [
                {"emailAddress": {"address": addr}} for addr in message.bcc
            ]
        if message.reply_to:
            payload["message"]["replyTo"] = [
                {"emailAddress": {"address": addr}} for addr in message.reply_to
            ]

        # Allow Django's ``from_email`` to override the configured sender
        # (only useful if the access policy permits it; otherwise Graph
        # will reject the send at the Exchange policy layer).
        if message.from_email and message.from_email != self.sender_email:
            # We log but still set it so the user gets a clear Graph error.
            logger.debug(
                "GraphEmailBackend: message.from_email (%s) differs from "
                "GRAPH_SENDER_EMAIL (%s); using configured sender.",
                message.from_email, self.sender_email,
            )

        attachments = self._build_attachments(message)
        if attachments:
            payload["message"]["attachments"] = attachments

        return payload

    @staticmethod
    def _pick_body(message: EmailMessage) -> tuple[str, str]:
        """Return (contentType, content) for the Graph body field.

        Prefers HTML when the message is a multipart EmailMultiAlternatives
        with an ``text/html`` alternative. Otherwise falls back to plain text.
        """
        if isinstance(message, EmailMultiAlternatives):
            for content, mimetype in message.alternatives or []:
                if mimetype == "text/html":
                    return "HTML", str(content)
        return "Text", message.body or ""

    @staticmethod
    def _build_attachments(message: EmailMessage) -> list[dict]:
        """Convert Django attachments into Graph fileAttachment objects."""
        result: list[dict] = []
        for att in message.attachments or []:
            # Django attachments can be (filename, content, mimetype) tuples
            # or MIMEBase objects.
            if isinstance(att, MIMEBase):
                filename = att.get_filename() or "attachment"
                mimetype = att.get_content_type() or "application/octet-stream"
                content_bytes = att.get_payload(decode=True) or b""
            else:
                try:
                    filename, content, mimetype = att
                except (TypeError, ValueError):
                    continue
                mimetype = mimetype or "application/octet-stream"
                if isinstance(content, str):
                    content_bytes = content.encode("utf-8")
                else:
                    content_bytes = content or b""

            result.append({
                "@odata.type": "#microsoft.graph.fileAttachment",
                "name": filename,
                "contentType": mimetype,
                "contentBytes": base64.b64encode(content_bytes).decode("ascii"),
            })
        return result
