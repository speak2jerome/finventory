"""Base settings shared across all environments."""
import os
from datetime import timedelta
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent.parent

SECRET_KEY = os.environ.get("DJANGO_SECRET_KEY")
if not SECRET_KEY:
    import warnings
    warnings.warn("DJANGO_SECRET_KEY not set! Using insecure default for development only.")
    SECRET_KEY = "django-insecure-dev-key-DO-NOT-USE-IN-PRODUCTION-!@#$%^&*()"

ALLOWED_HOSTS = []

# ---------------------------------------------------------------------------
# Application definition
# ---------------------------------------------------------------------------
DJANGO_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
]

THIRD_PARTY_APPS = [
    "rest_framework",
    "rest_framework_simplejwt",
    "django_filters",
    "corsheaders",
    "django_apscheduler",
]

LOCAL_APPS = [
    "apps.core",
    "apps.users",
    "apps.accounts",
    "apps.categories",
    "apps.ledger",
    "apps.recurring",
    "apps.investments",
    "apps.liabilities",
    "apps.goals",
    "apps.wealth",
    "apps.reports",
    "apps.notifications",
    "apps.audit",
    "apps.admin_portal",
    "apps.dbops",
    "apps.db_console",
]

INSTALLED_APPS = DJANGO_APPS + THIRD_PARTY_APPS + LOCAL_APPS

MIDDLEWARE = [
    "corsheaders.middleware.CorsMiddleware",
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "apps.users.middleware.PasswordPolicyMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "pfin.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

WSGI_APPLICATION = "pfin.wsgi.application"

# ---------------------------------------------------------------------------
# Auth
# ---------------------------------------------------------------------------
AUTH_USER_MODEL = "users.User"

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator", "OPTIONS": {"min_length": 10}},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
    {"NAME": "apps.users.validators.UppercaseValidator"},
    {"NAME": "apps.users.validators.LowercaseValidator"},
    {"NAME": "apps.users.validators.DigitValidator"},
    {"NAME": "apps.users.validators.SpecialCharacterValidator"},
]

PASSWORD_EXPIRY_DAYS = 180
MAX_SESSIONS_PER_USER = 2

# ---------------------------------------------------------------------------
# REST Framework
# ---------------------------------------------------------------------------
REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": [
        "rest_framework_simplejwt.authentication.JWTAuthentication",
    ],
    "DEFAULT_PERMISSION_CLASSES": [
        "rest_framework.permissions.IsAuthenticated",
    ],
    "DEFAULT_PAGINATION_CLASS": "apps.core.pagination.StandardResultsPagination",
    "PAGE_SIZE": 25,
    "DEFAULT_FILTER_BACKENDS": [
        "django_filters.rest_framework.DjangoFilterBackend",
        "rest_framework.filters.SearchFilter",
        "rest_framework.filters.OrderingFilter",
    ],
    "DEFAULT_THROTTLE_CLASSES": [
        "rest_framework.throttling.AnonRateThrottle",
        "rest_framework.throttling.UserRateThrottle",
    ],
    "DEFAULT_THROTTLE_RATES": {
        "anon": "30/minute",
        "user": "120/minute",
        "login": "5/minute",
        # Password reset throttle: 3 requests per hour per IP. Tight
        # enough to stop reset-spam attacks against a known email,
        # loose enough that a legitimate user who fat-fingers their
        # email twice still has one retry left.
        "password_reset": "3/hour",
        "signup_otp": "5/hour",
    },
    "EXCEPTION_HANDLER": "apps.core.exceptions.custom_exception_handler",
}

# ---------------------------------------------------------------------------
# Email (Microsoft Graph transactional mail)
# ---------------------------------------------------------------------------
# Reads credentials from environment variables. If any are missing, falls
# back to Django's console backend so development never blocks on Azure setup.
GRAPH_TENANT_ID = os.environ.get("GRAPH_TENANT_ID", "")
GRAPH_CLIENT_ID = os.environ.get("GRAPH_CLIENT_ID", "")
GRAPH_CLIENT_SECRET = os.environ.get("GRAPH_CLIENT_SECRET", "")
GRAPH_SENDER_EMAIL = os.environ.get("GRAPH_SENDER_EMAIL", "noreply@zynxtech.in")

if GRAPH_TENANT_ID and GRAPH_CLIENT_ID and GRAPH_CLIENT_SECRET:
    EMAIL_BACKEND = "apps.core.email_graph.GraphEmailBackend"
else:
    # Dev-friendly default: print emails to the runserver console.
    EMAIL_BACKEND = "django.core.mail.backends.console.EmailBackend"

DEFAULT_FROM_EMAIL = GRAPH_SENDER_EMAIL
SERVER_EMAIL = GRAPH_SENDER_EMAIL

# Static fallback frontend URL used when we can't infer one from the
# inbound request (e.g. for scheduled jobs that have no HTTP context).
# Must include scheme and have NO trailing slash.
FRONTEND_BASE_URL = os.environ.get("FRONTEND_BASE_URL", "http://localhost:5173")

# Allow-list of frontend origins this backend will mint links for.
# When the password-reset / welcome / temp-password emails are sent in
# response to an HTTP request, the resolver inspects the request's
# ``Origin`` / ``Referer`` / ``Host`` headers and uses the first one
# that appears in this list. Any origin NOT in the list is rejected
# and we silently fall back to ``FRONTEND_BASE_URL``.
#
# Set this in production via ``FRONTEND_ALLOWED_ORIGINS`` as a
# comma-separated string, e.g.
#
#     FRONTEND_ALLOWED_ORIGINS=https://finventory.zynxtech.in,https://staging.finventory.zynxtech.in
#
# Without it, the backend will only ever use ``FRONTEND_BASE_URL`` for
# email links, regardless of which frontend the user actually came from.
_raw_origins = os.environ.get(
    "FRONTEND_ALLOWED_ORIGINS",
    # Sensible default: localhost dev + the static fallback. Override
    # in production via the env var above.
    f"http://localhost:5173,http://127.0.0.1:5173,{FRONTEND_BASE_URL}",
)
FRONTEND_ALLOWED_ORIGINS = [
    o.strip().rstrip("/") for o in _raw_origins.split(",") if o.strip()
]

# Display name used in email subject lines and bodies.
SITE_NAME = os.environ.get("SITE_NAME", "Finventory")

# Brand owner shown alongside SITE_NAME in emails and the UI
# (e.g. "Finventory by ZynxTech"). Override via env if you fork.
SITE_OWNER = os.environ.get("SITE_OWNER", "ZynxTech")

# Where DB backups go on disk. The dbops scheduler creates this
# directory on first use. Override per environment if you want
# backups on a network share or volume.
BACKUP_DIR = os.environ.get(
    "BACKUP_DIR", str(BASE_DIR / "backups"),
)

# How long a self-service password reset token is valid (minutes).
# 15 minutes is the industry standard for password reset tokens — long
# enough that users can switch from email to browser without rushing,
# short enough to limit the blast radius of an intercepted link.
PASSWORD_RESET_TOKEN_TTL_MINUTES = int(os.environ.get("PASSWORD_RESET_TOKEN_TTL_MINUTES", "15"))

# ---------------------------------------------------------------------------
# Simple JWT
# ---------------------------------------------------------------------------
SIMPLE_JWT = {
    "ACCESS_TOKEN_LIFETIME": timedelta(minutes=30),
    "REFRESH_TOKEN_LIFETIME": timedelta(days=7),
    "ROTATE_REFRESH_TOKENS": True,
    "BLACKLIST_AFTER_ROTATION": True,
    "AUTH_HEADER_TYPES": ("Bearer",),
}

# ---------------------------------------------------------------------------
# Internationalization
# ---------------------------------------------------------------------------
LANGUAGE_CODE = "en-us"
TIME_ZONE = "UTC"
USE_I18N = True
USE_TZ = True

# ---------------------------------------------------------------------------
# Static files
# ---------------------------------------------------------------------------
STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"

# ---------------------------------------------------------------------------
# Default primary key field type
# ---------------------------------------------------------------------------
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
