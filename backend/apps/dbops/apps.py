"""Database operations app — backups, restores, and the daily scheduler."""
from django.apps import AppConfig


class DBOpsConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.dbops"
    label = "dbops"
    verbose_name = "Database Operations"

    def ready(self) -> None:
        # The APScheduler must NOT start under management commands
        # like ``migrate``, ``makemigrations``, ``shell`` or ``test``,
        # otherwise we end up scheduling jobs in throwaway processes
        # and double-firing in production. Only start it when the
        # process is actually serving HTTP traffic (runserver / wsgi).
        import os
        import sys

        run_main_or_wsgi = (
            os.environ.get("RUN_MAIN") == "true"  # set by Django runserver child process
            or "wsgi" in sys.argv[0].lower()
            or "asgi" in sys.argv[0].lower()
            or "gunicorn" in sys.argv[0].lower()
            or "uvicorn" in sys.argv[0].lower()
            or "daphne" in sys.argv[0].lower()
        )
        if not run_main_or_wsgi:
            return

        try:
            from apps.dbops.scheduler import start_scheduler
            start_scheduler()
        except Exception:
            # Never crash app startup over a scheduler issue.
            import logging
            logging.getLogger(__name__).exception(
                "dbops: failed to start the backup scheduler"
            )
