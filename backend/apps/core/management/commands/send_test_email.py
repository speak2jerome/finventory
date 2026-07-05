"""Send a test email via the configured email backend.

Usage::

    python manage.py send_test_email you@example.com
    python manage.py send_test_email you@example.com --html
    python manage.py send_test_email you@example.com --subject "Hello"

Verifies that:

1. ``EMAIL_BACKEND`` is wired up
2. For ``GraphEmailBackend``: Azure AD credentials, the access token
   acquisition, and the ``Mail.Send`` Application Access Policy all work
3. The recipient actually receives the email

Exit code 0 on success, 1 on failure (useful for CI health checks).
"""
from __future__ import annotations

import sys
from typing import Any

from django.conf import settings
from django.core.mail import EmailMultiAlternatives
from django.core.management.base import BaseCommand, CommandError


class Command(BaseCommand):
    help = "Send a test email via the configured email backend."

    def add_arguments(self, parser: Any) -> None:
        parser.add_argument(
            "recipient",
            help="Email address to send the test message to.",
        )
        parser.add_argument(
            "--subject",
            default="Finventory test email",
            help="Custom subject line (default: 'Finventory test email').",
        )
        parser.add_argument(
            "--html",
            action="store_true",
            help="Also include an HTML alternative in the message.",
        )

    def handle(self, *args: Any, **options: Any) -> None:
        recipient = options["recipient"]
        subject = options["subject"]
        include_html = options["html"]

        self.stdout.write(self.style.MIGRATE_HEADING("Email configuration"))
        self.stdout.write(f"  EMAIL_BACKEND:       {settings.EMAIL_BACKEND}")
        self.stdout.write(f"  DEFAULT_FROM_EMAIL:  {settings.DEFAULT_FROM_EMAIL}")
        graph_sender = getattr(settings, "GRAPH_SENDER_EMAIL", "(unset)")
        self.stdout.write(f"  GRAPH_SENDER_EMAIL:  {graph_sender}")
        self.stdout.write(f"  Recipient:           {recipient}")
        self.stdout.write("")

        text_body = (
            "Hello from Finventory by ZynxTech!\n\n"
            "This is a test email sent from the Django backend to verify "
            "that the transactional email pipeline is working correctly.\n\n"
            f"Subject: {subject}\n"
            f"Sent via: {settings.EMAIL_BACKEND}\n\n"
            "If you received this, you can safely delete it."
        )

        html_body = (
            "<div style='font-family:system-ui,sans-serif;max-width:520px;'>"
            "<h2 style='color:#1f2937;'>Finventory test email</h2>"
            "<p>Hello from the Finventory Django backend (by ZynxTech)!</p>"
            "<p>This message confirms that the transactional email pipeline "
            "is wired up correctly.</p>"
            "<hr/>"
            f"<p style='color:#6b7280;font-size:12px;'>Backend: "
            f"<code>{settings.EMAIL_BACKEND}</code></p>"
            "</div>"
        )

        message = EmailMultiAlternatives(
            subject=subject,
            body=text_body,
            from_email=settings.DEFAULT_FROM_EMAIL,
            to=[recipient],
        )
        if include_html:
            message.attach_alternative(html_body, "text/html")

        self.stdout.write("Sending...")
        try:
            sent = message.send(fail_silently=False)
        except Exception as exc:
            raise CommandError(f"Email send failed: {exc}") from exc

        if sent == 0:
            self.stderr.write(self.style.ERROR("No emails were sent."))
            sys.exit(1)

        self.stdout.write(
            self.style.SUCCESS(f"Success — {sent} email sent to {recipient}.")
        )
