# Deployment guide

This guide covers deploying **Finventory** to production. The backend ships with a hardened `pfin.settings.production` module driven entirely by environment variables, so no code changes are required to go from development (SQLite) to production (PostgreSQL).

> ⚠️ **Before you deploy:** generate a fresh `DJANGO_SECRET_KEY`, use a real database, and rotate any credentials that ever lived in a local `.env`. Never commit secrets.

---

## Architecture in production

```
Browser ──HTTPS──▶  Reverse proxy / CDN  ──▶  gunicorn ──▶  Django (pfin.wsgi)
                          │                                      │
                          ├── serves the built React SPA         └── PostgreSQL
                          └── serves /static (collected assets)
```

- **Backend** — Django + DRF served by **gunicorn** behind a reverse proxy (nginx, a managed App Service, etc.).
- **Frontend** — the Vite build output (`frontend/dist/`) served as static files by the reverse proxy / CDN, with an SPA fallback to `index.html`.
- **Database** — PostgreSQL (the `production` settings default to the `postgresql` engine).
- **Email** — Microsoft Graph transactional mail (optional; falls back to the console backend if unset).

---

## 1. Prerequisites

- Python 3.12+
- PostgreSQL 14+
- Node.js 20+ (to build the frontend)
- A reverse proxy (nginx) or a managed platform (Azure App Service, Render, Railway, Fly.io, etc.)

---

## 2. Backend environment variables

Set these on your platform (App Service application settings, container env, systemd unit, etc.). See [`backend/.env.example`](backend/.env.example) for the full annotated list.

| Variable | Required | Description |
|---|:---:|---|
| `DJANGO_SETTINGS_MODULE` | ✅ | Set to `pfin.settings.production` |
| `DJANGO_SECRET_KEY` | ✅ | 50+ random chars — `python -c "import secrets; print(secrets.token_urlsafe(50))"` |
| `ALLOWED_HOSTS` | ✅ | Comma-separated hostnames, e.g. `app.example.com` |
| `DB_NAME` `DB_USER` `DB_PASSWORD` `DB_HOST` `DB_PORT` | ✅ | PostgreSQL connection settings |
| `CORS_ALLOWED_ORIGINS` | ✅ | Comma-separated frontend origins, e.g. `https://app.example.com` |
| `FRONTEND_BASE_URL` | ✅ | Base URL used to build links in emails (no trailing slash) |
| `FRONTEND_ALLOWED_ORIGINS` | ✅ | Allow-list of origins permitted in email links (host-header-injection guard) |
| `GRAPH_TENANT_ID` `GRAPH_CLIENT_ID` `GRAPH_CLIENT_SECRET` `GRAPH_SENDER_EMAIL` | ⛔️ optional | Microsoft Graph credentials; omit to use the console email backend |
| `LOG_FILE` | ⛔️ optional | Path for the file log handler (default `/var/log/myfinventory/app.log`) |
| `BACKUP_DIR` | ⛔️ optional | Where scheduled DB backups are written |

`pfin.settings.production` already enables: `SECURE_SSL_REDIRECT`, HSTS (1 year, preload), secure/HttpOnly/`SameSite=Strict` cookies, `X-Frame-Options: DENY`, nosniff, `ATOMIC_REQUESTS`, connection pooling, and tightened throttle rates.

---

## 3. Database

```bash
cd backend
export DJANGO_SETTINGS_MODULE=pfin.settings.production
pip install -r requirements/base.txt psycopg2-binary   # Postgres driver

python manage.py migrate
python manage.py createsuperuser
```

---

## 4. Static files & the SPA

**Build the frontend:**

```bash
cd frontend
npm ci
npm run build          # outputs to frontend/dist/
```

**Collect Django static assets (admin, DRF browsable API):**

```bash
cd backend
python manage.py collectstatic --noinput   # -> backend/staticfiles/
```

Serve `frontend/dist/` and `backend/staticfiles/` from your reverse proxy or CDN, with an SPA fallback that returns `index.html` for unknown non-`/api` routes.

> **Note:** `production.py` sets `STATIC_ROOT` but does not bundle a static-file server. To have Django/gunicorn serve `/static` directly (no nginx), add [WhiteNoise](https://whitenoise.readthedocs.io/): install it, add `whitenoise.middleware.WhiteNoiseMiddleware` immediately after `SecurityMiddleware`, and set `STORAGES["staticfiles"]` to WhiteNoise's compressed manifest storage. Otherwise serve static files from your proxy/CDN.

---

## 5. Run the app

```bash
cd backend
gunicorn pfin.wsgi:application \
    --bind 0.0.0.0:8000 \
    --workers 2 --threads 4 \
    --timeout 120 \
    --access-logfile - --error-logfile -
```

Put gunicorn behind nginx (TLS termination, static serving, gzip) or a managed platform's built-in proxy.

---

## 6. Scheduled backups

A daily database backup runs in-process via `django-apscheduler` (configurable time, retention, and enable/disable from the admin portal). It uses a DB-backed job store with row locking so it won't double-fire across workers.

> On horizontally-scaled deployments (multiple instances), run the scheduler on a single instance or replace it with a platform cron invoking `python manage.py backup_db`. Backups are written to local disk (`BACKUP_DIR`) — mount persistent storage if the filesystem is ephemeral.

---

## 7. Platform notes

### Generic VPS (nginx + gunicorn + systemd)
1. Provision PostgreSQL and set the env vars above.
2. `migrate`, `collectstatic`, build the frontend.
3. Run gunicorn under systemd; front it with nginx for TLS, static serving, and the SPA fallback.

### Docker
Build a backend image that installs `requirements/base.txt` + `psycopg2-binary`, runs `migrate` + `collectstatic` on start, then execs gunicorn. Serve the frontend build from nginx or a separate static host. Inject all configuration via `--env` / secrets.

### Azure App Service (Linux, Python 3.12)
- Set the environment variables above in **Configuration → Application settings** (or Key Vault references).
- Point the startup command at gunicorn (`gunicorn pfin.wsgi:application`), or run `migrate`/`collectstatic` from a startup script.
- Use **PostgreSQL Flexible Server** and enable **Application Insights** for telemetry.

---

## Pre-launch checklist

- [ ] `DJANGO_SETTINGS_MODULE=pfin.settings.production`
- [ ] Fresh `DJANGO_SECRET_KEY` (never reused from a dev `.env`)
- [ ] `ALLOWED_HOSTS` and `CORS_ALLOWED_ORIGINS` set to real hostnames
- [ ] PostgreSQL configured; `migrate` run
- [ ] Frontend built; static files collected and served with an SPA fallback
- [ ] TLS enabled end-to-end (the app forces HTTPS and HSTS)
- [ ] Microsoft Graph email credentials set (or console fallback accepted)
- [ ] Persistent storage mounted for `BACKUP_DIR` if the filesystem is ephemeral
- [ ] Any credential that ever touched a local `.env` has been rotated
