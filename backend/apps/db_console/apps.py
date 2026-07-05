"""Read-only DB query console for admins."""
from django.apps import AppConfig


class DBConsoleConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.db_console"
    label = "db_console"
    verbose_name = "Database Console"
