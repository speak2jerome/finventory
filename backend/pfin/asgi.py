"""ASGI config for pfin project."""
import os
from pathlib import Path

# Load backend/.env if present (dev / self-hosted). On Azure App Service etc.
# env vars come from the platform and this is a no-op.
try:
    from dotenv import load_dotenv
    _ENV_PATH = Path(__file__).resolve().parent.parent / ".env"
    if _ENV_PATH.exists():
        load_dotenv(_ENV_PATH)
except ImportError:
    pass

from django.core.asgi import get_asgi_application

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "pfin.settings.development")

application = get_asgi_application()
