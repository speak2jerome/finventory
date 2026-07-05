"""AppConfig for apps.core.

Registering this as a Django app lets Django discover management commands
under ``apps/core/management/commands/``. The app has no migrations of its
own — all models in ``apps.core.models`` are abstract base classes used by
other apps.
"""
from django.apps import AppConfig


class CoreConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.core"
    label = "core"
    verbose_name = "Core"
