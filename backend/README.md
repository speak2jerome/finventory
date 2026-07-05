# Finventory — Backend (Django REST API)

The Django REST Framework API for **Finventory**, a personal-finance platform for the Indian market. See the [root README](../README.md) for the full project overview and the [technical documentation](../docs/TECHNICAL_DOCUMENTATION.md) for calculation formulas and domain rules.

## Stack

Python 3.12 · Django 5.1 · Django REST Framework · SimpleJWT · django-filter · django-apscheduler · `pyxirr` · MSAL

## Quick start

```bash
python -m venv venv
source venv/bin/activate            # Windows: venv\Scripts\activate
pip install -r requirements/dev.txt

cp .env.example .env                # then set DJANGO_SECRET_KEY (see below)
python -c "import secrets; print(secrets.token_urlsafe(50))"

python manage.py migrate
python manage.py createsuperuser
python manage.py runserver          # http://127.0.0.1:8000
```

## Settings modules

Configuration is split by environment and selected via `DJANGO_SETTINGS_MODULE`:

| Module | Purpose |
|---|---|
| `pfin.settings.base` | Shared configuration (DRF, JWT, throttling, email, password policy) |
| `pfin.settings.development` | SQLite, `DEBUG=True`, permissive CORS *(default)* |
| `pfin.settings.production` | PostgreSQL, HSTS, secure cookies, SSL redirect, strict CORS |
| `pfin.settings.test` | In-memory SQLite, fast hasher, throttling disabled |

All secrets and environment-specific values come from environment variables — see [`.env.example`](.env.example). In development, `manage.py` and `wsgi.py` auto-load `backend/.env`; in production, set real environment variables on the platform (never commit `.env`).

## Apps

| App | Responsibility |
|---|---|
| `core` | Shared engines — tax service, goal-seek, schedule engine, calculators, email (Graph), permissions, base models |
| `users` | Custom email-based user model, JWT auth, OTP signup, sessions, password policy, legal consent |
| `accounts` | Financial accounts; balances derived from the ledger |
| `categories` | Two-level category hierarchy + India-aware emoji mapper |
| `ledger` | Transactions — the single validated source of truth for all money movement |
| `recurring` | Recurring rule templates + maker-checker approval workflow |
| `investments` | 22 instrument types with per-type calculators (XIRR, CAGR, maturity, projections) |
| `liabilities` | 11 loan types, amortization, prepayment, credit-card lifecycle, restructure |
| `goals` | 9 goal types + retirement/future-cost/debt-freedom calculators |
| `wealth` | Net worth, snapshots, history, financial-health score |
| `reports` | Analytics, cashflow, Sankey diagram data, unified calendar |
| `notifications` | User alerts + generators |
| `audit` | Append-only audit trail (actor, IP, JSON diff) |
| `admin_portal` | Staff dashboards, user provisioning, group/feature RBAC |
| `dbops` | Scheduled + on-demand database backup/restore |
| `db_console` | OTP-gated, sanitized, read-only in-app SQL console |

## API

All endpoints are versioned under `/api/v1/` and authenticated with a Bearer JWT (except auth/registration and password-reset flows). Highlights:

```
/api/v1/auth/            # login, refresh, signup (OTP), password reset/change
/api/v1/accounts/        # financial accounts
/api/v1/transactions/    # the ledger
/api/v1/categories/
/api/v1/recurring/       # rules + approval queue
/api/v1/investments/     /liabilities/    /goals/    /wealth/
/api/v1/reports/         # analytics, cashflow, calendar
/api/v1/notifications/   /audit/
/api/v1/calculators/     /tax/            # standalone finance & tax calculators
/api/v1/admin/           # staff portal, dbops, db-console
```

## Management commands

```bash
python manage.py generate_recurring       # materialize due recurring instances (cron-friendly)
python manage.py generate_notifications   # create upcoming-due alerts
python manage.py backup_db                # on-demand DB backup (Unix exit codes)
python manage.py restore_backup --yes-i-really-mean-it <id>
python manage.py send_test_email <addr>   # verify the Microsoft Graph email chain
```

## Testing

```bash
pip install -r requirements/test.txt
pytest
```
