"""Development settings — SQLite, DEBUG=True, permissive CORS."""
from .base import *  # noqa: F401, F403

DEBUG = True

ALLOWED_HOSTS = ["*"]

# ---------------------------------------------------------------------------
# Database — SQLite for development
# ---------------------------------------------------------------------------
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": BASE_DIR / "db.sqlite3",
    }
}

# ---------------------------------------------------------------------------
# CORS — allow all in dev
# ---------------------------------------------------------------------------
CORS_ALLOW_ALL_ORIGINS = True

# ---------------------------------------------------------------------------
# Throttling — relaxed in dev
# ---------------------------------------------------------------------------
REST_FRAMEWORK["DEFAULT_THROTTLE_RATES"] = {  # noqa: F405
    "anon": "1000/minute",
    "user": "5000/minute",
    # Keep auth-flow throttles stricter even in dev so the throttle logic
    # stays exercised. The numbers are bumped slightly so manual testing
    # doesn't trip them, but stay close to production ratios.
    "login": "20/minute",
    "signup_otp": "20/hour",
    "password_reset": "10/hour",
}
