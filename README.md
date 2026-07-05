<div align="center">

# 💰 Finventory

### A full-stack personal finance platform for the Indian financial ecosystem

Track, analyse, simulate and plan across **22 investment instruments**, **11 liability types**, **9 goal categories**, and the full **Indian income-tax regime** — with double-entry-style ledgering, XIRR/amortization engines, what-if simulation, and a hardened, auditable admin surface.

[![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![Django](https://img.shields.io/badge/Django-5.1-092E20?logo=django&logoColor=white)](https://www.djangoproject.com/)
[![DRF](https://img.shields.io/badge/DRF-3.15-A30000?logo=django&logoColor=white)](https://www.django-rest-framework.org/)
[![React](https://img.shields.io/badge/React-19-61DAFB?logo=react&logoColor=black)](https://react.dev/)
[![TypeScript](https://img.shields.io/badge/TypeScript-5.9-3178C6?logo=typescript&logoColor=white)](https://www.typescriptlang.org/)
[![Vite](https://img.shields.io/badge/Vite-8-646CFF?logo=vite&logoColor=white)](https://vite.dev/)
[![Tailwind CSS](https://img.shields.io/badge/Tailwind-4-06B6D4?logo=tailwindcss&logoColor=white)](https://tailwindcss.com/)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-ready-4169E1?logo=postgresql&logoColor=white)](https://www.postgresql.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

</div>

---

## Overview

**Finventory** is a production-grade personal-finance management application built as a Django REST API and a React 19 single-page app. It goes well beyond expense tracking: every rupee flows through a single validated transaction service into an append-only, double-entry-style ledger, and dedicated calculation engines power instrument-specific analytics — XIRR for SIPs, amortization and prepayment analysis for loans, inflation-adjusted retirement projections, and a full FY 2025-26 Indian tax engine with old-vs-new regime comparison.

It is designed for the Indian market specifically: 22 investment instruments (from equities and mutual funds to PPF, EPF, NPS, SGB, SSY, SCSS and crypto), 11 liability types, and native handling of HRA, 80C/80D/24B deductions, capital gains, surcharge, cess, and advance-tax scheduling.

> 📊 **Deep dive:** the calculation formulas, domain model, and tax logic are fully documented in **[docs/TECHNICAL_DOCUMENTATION.md](docs/TECHNICAL_DOCUMENTATION.md)**.

### By the numbers

| | |
|---|---|
| **Backend** | Django 5.1 + DRF · 16 modular apps · ~19k lines of Python |
| **Frontend** | React 19 + TypeScript · 41 pages · ~40 reusable components · ~20k lines of TS/TSX |
| **Domain** | 22 investment types · 11 liability types · 9 goal types · 10 recurring categories |
| **API** | Versioned REST (`/api/v1`) · JWT auth · role- & feature-based access control |

---

## Table of contents

- [Feature highlights](#feature-highlights)
- [Architecture](#architecture)
- [Tech stack](#tech-stack)
- [Engineering highlights](#engineering-highlights)
- [Getting started](#getting-started)
- [Project structure](#project-structure)
- [Testing](#testing)
- [Deployment](#deployment)
- [Screenshots](#screenshots)
- [License](#license)

---

## Feature highlights

### 💸 Money management
- **Unified ledger** — a single `TransactionService` handles all 7 transaction types (income, expense, transfer, investment buy/sell, liability payment, adjustment) with per-type validation and balance effects.
- **Double-entry-style integrity** — account balances are never written directly; they are derived from posted credits/debits under row locks, and initial balances are recorded as auditable adjustment transactions.
- **Void, don't delete** — reversing a transaction restores the exact balance effect and preserves the record (append-only `[VOIDED]` history) instead of hard-deleting.
- **Smart categories** — two-level category hierarchy with ~180 India-aware emoji suggestions (Swiggy, Zomato, Ola, UPI, SIP, EMI, LIC, GST/TDS…) and per-user seeded defaults.
- **Recurring engine** — rule templates across 7 frequencies with a maker-checker **approve / edit-and-approve / skip** queue, auto-post, pause/resume, and cross-linking to SIPs, EMIs, goals, and advance-tax rules.

### 📈 Wealth & analytics
- **22 investment instruments** with type-specific math: equity/crypto P&L and CAGR, **SIP XIRR** (via `pyxirr`), FD/RD maturity, PPF 15-year projection, SGB coupon + capital-gain, real-estate yield, bond YTM.
- **11 liability types** with EMI tracking, amortization schedules, **prepayment impact** (reduce-tenure vs reduce-EMI), credit-card payoff projection, foreclosure charge breakdown, and restructure/balance-transfer history.
- **Net-worth engine** — real-time net worth from accounts + investments − liabilities, point-in-time snapshots, month-range history, allocation breakdowns, and a 0–100 financial-health score.
- **Sankey cashflow diagram** and rich Recharts visualizations (net-worth area charts, allocation donuts, sparklines).

### 🎯 Planning & simulation
- **Goal planning** across 9 goal types with retirement-corpus, future-cost, and avalanche/snowball debt-freedom calculators.
- **Goal-seek solver** — reverse-engineer scenarios for loans, credit cards, SIPs, deposits, tax-saving, real estate, and portfolios; convert any result into a Goal + linked recurring rule in one click.
- **What-if timeline simulation** — model EMI/rate changes, lump-sum prepayments, and SIP step-ups, and see baseline-vs-simulated interest saved, months saved, and additional corpus.
- **3-segment schedule engine** — reconstructs a loan/investment's *simulated past*, splices in *actual recorded* payments, reconciles balance drift, and *projects the future* with gap and anomaly detection.

### 🧾 Indian tax engine
- FY 2025-26 (AY 2026-27) aligned, **old-vs-new regime comparison**, slab tax, 87A rebate, surcharge, cess.
- Per-income-type rules: salary/HRA, 44ADA/44AD presumptive, house-property rental, capital gains (LTCG/STCG/flat-30% crypto), dividend/interest — plus advance-tax scheduling.

### 🔐 Security & operations
- **JWT auth** (SimpleJWT) hardened with multi-step **OTP signup**, self-service password reset, brute-force lockout, **device-fingerprint-bound refresh tokens**, and concurrent-session caps.
- **DB-driven RBAC** — feature/group entitlements gate capabilities per user; versioned Terms-of-Service consent recorded with IP + timestamp.
- **Guarded in-app SQL console** — OTP-gated, read-only, with a six-layer SQL sanitizer and per-user query audit log.
- **Scheduled DB backups** — daily APScheduler job with engine-aware SQLite/PostgreSQL backup & restore, retention cleanup, and CLI commands.
- **Append-only audit trail** — every state change logged with actor, IP, user-agent, and a JSON diff.
- **Transactional email** via Microsoft Graph (OAuth2 app-only) with graceful console fallback in development.

---

## Architecture

```mermaid
flowchart LR
    subgraph Client["🖥️ Frontend — React 19 SPA"]
        UI["Pages & Components<br/>(Radix + Tailwind)"]
        RQ["TanStack Query<br/>data layer"]
        AX["Axios client<br/>(silent JWT refresh)"]
        UI --> RQ --> AX
    end

    subgraph API["⚙️ Backend — Django REST Framework"]
        direction TB
        MW["Middleware<br/>(CORS · password policy · JWT)"]
        V["ViewSets<br/>/api/v1/*"]
        SVC["Service layer<br/>(atomic, row-locked)"]
        ENG["Engines<br/>tax · goal-seek · schedule · calculators"]
        MODELS["Models<br/>(UUID PK · soft-delete · audit)"]
        MW --> V --> SVC --> MODELS
        SVC --> ENG
    end

    subgraph Infra["🗄️ Infrastructure"]
        DB[("PostgreSQL / SQLite")]
        MAIL["Microsoft Graph<br/>(transactional email)"]
        SCHED["APScheduler<br/>(daily backups)"]
    end

    AX -- "HTTPS · Bearer JWT" --> MW
    MODELS --> DB
    ENG --> MAIL
    SCHED --> DB
```

The backend follows a **thin-views / fat-services** pattern: HTTP handlers stay minimal while business logic lives in testable service classes that wrap state changes in atomic, row-locked database transactions. Cross-cutting concerns — the tax service, goal-seek solvers, the schedule engine, and per-instrument calculators — live in the shared `core` app and are composed by the domain services.

---

## Tech stack

| Layer | Technologies |
|---|---|
| **Backend** | Python 3.12 · Django 5.1 · Django REST Framework · SimpleJWT · django-filter · django-apscheduler · `pyxirr` · MSAL |
| **Frontend** | React 19 · TypeScript 5.9 · Vite 8 · Tailwind CSS 4 · TanStack Query 5 · React Router 7 · React Hook Form · Zod · Recharts · Radix UI · CodeMirror |
| **Data** | PostgreSQL (production) · SQLite (development) |
| **Auth & security** | JWT with rotation/blacklist · OTP email verification · device-fingerprint binding · RBAC · CSP · HSTS |
| **Tooling** | pytest · pytest-django · factory-boy · ESLint · TypeScript strict |

---

## Engineering highlights

Things in this codebase that go beyond a typical CRUD app:

- **Concurrency-safe money** — balance mutations use `select_for_update()` row locks plus `F()`-expression updates, transfers lock accounts in a consistent PK order to avoid deadlocks, and every state change is wrapped in `@transaction.atomic` so a record and its balance effect commit or roll back together.
- **Idempotent everything** — recurring generation is guarded by a `UniqueConstraint (rule, scheduled_date)` + `get_or_create`; net-worth snapshots and credit-card statements use `update_or_create`; double-void and double-approve are blocked by re-checking status under lock.
- **Refresh-token theft mitigation** — refresh tokens are bound to a SHA-256 device fingerprint; a token replayed from a different browser is rejected, the session revoked, and the token blacklisted.
- **Defense-in-depth SQL console** — a read-only DB connection (SQLite `mode=ro` / Postgres `readonly`), an opaque-subquery execution wrapper, server-controlled `LIMIT/OFFSET`, and a whole-word deny-list sanitizer that ignores string literals — six independently-sufficient layers.
- **Host-header injection defense** — password-reset email links are built only from an allow-listed `Origin/Referer/Host`, closing the "reset link points to evil.com" attack.
- **Real financial algorithms** — `pyxirr` XIRR for irregular SIP cashflows, Newton-Raphson root-finding for effective interest rates, closed-form amortization with rounding correction, and FY-windowed deduction extraction.
- **Layered admin detection** — admin access requires any of three independent signals (`role`, `is_superuser`, group slug) so a single mis-set flag can never silently grant or revoke privilege.

---

## Getting started

### Prerequisites
- **Python 3.12+**
- **Node.js 20+** and npm
- (Optional) **PostgreSQL 14+** for a production-like setup — SQLite works out of the box for development.

### 1. Backend

```bash
cd backend

# Create and activate a virtual environment
python -m venv venv
# Windows:
venv\Scripts\activate
# macOS/Linux:
source venv/bin/activate

# Install dependencies
pip install -r requirements/dev.txt

# Configure environment
cp .env.example .env
# Generate a secret key and paste it into .env as DJANGO_SECRET_KEY:
python -c "import secrets; print(secrets.token_urlsafe(50))"

# Migrate and create an admin user
python manage.py migrate
python manage.py createsuperuser

# Run the API (http://127.0.0.1:8000)
python manage.py runserver
```

> Email (OTP, password reset, etc.) falls back to the **console backend** automatically when no Microsoft Graph credentials are set — no cloud setup needed for local development. OTP codes print to the runserver console.

### 2. Frontend

```bash
cd frontend

npm install
npm run dev        # http://localhost:5173 — proxies /api to the backend at :8000
```

The Vite dev server proxies `/api` → `http://127.0.0.1:8000`, so run both servers side by side. Build a production bundle with `npm run build`.

---

## Project structure

```
Finventory/
├── backend/                     # Django REST API
│   ├── apps/
│   │   ├── core/                # Shared engines: tax, goal-seek, schedule, email, permissions
│   │   ├── users/               # Custom user model, JWT auth, OTP, sessions, legal consent
│   │   ├── accounts/            # Financial accounts (balances derived from the ledger)
│   │   ├── categories/          # Two-level categories + emoji mapper
│   │   ├── ledger/              # Transactions — the single source of truth
│   │   ├── recurring/           # Recurring rules + maker-checker approval queue
│   │   ├── investments/         # 22 instrument types + calculators
│   │   ├── liabilities/         # 11 loan types, amortization, credit-card lifecycle
│   │   ├── goals/               # 9 goal types + planning calculators
│   │   ├── wealth/              # Net worth, snapshots, health score
│   │   ├── reports/             # Analytics, cashflow, Sankey, calendar
│   │   ├── notifications/       # Alerts + generators
│   │   ├── audit/               # Append-only audit trail
│   │   ├── admin_portal/        # Staff dashboards, user & group management
│   │   ├── dbops/               # Scheduled DB backup/restore
│   │   └── db_console/          # OTP-gated, sanitized read-only SQL console
│   ├── pfin/settings/           # base · development · production · test
│   └── requirements/            # base · dev · test
├── frontend/                    # React 19 + TypeScript SPA
│   └── src/
│       ├── pages/               # 41 route pages (dashboard, admin, calculators…)
│       ├── components/          # UI kit, forms, charts, instruments, admin
│       ├── lib/                 # Axios client, TanStack Query keys, formatters
│       ├── hooks/               # Per-domain data hooks
│       ├── schemas/             # Zod metadata schemas mirroring the backend
│       └── routes/              # Nested, guarded router
├── docs/                        # Technical & business-logic documentation
├── DEPLOYMENT.md                # Production deployment guide
└── README.md
```

---

## Testing

```bash
cd backend
pip install -r requirements/test.txt
pytest                     # pytest + pytest-django, factory-boy fixtures
```

```bash
cd frontend
npm run lint               # ESLint (TypeScript strict)
npm run build              # type-checks via tsc -b, then builds
```

---

## Deployment

The backend ships with a hardened `production.py` (PostgreSQL, HSTS, secure cookies, SSL redirect, strict CORS, tiered throttling) driven entirely by environment variables. See **[DEPLOYMENT.md](DEPLOYMENT.md)** for a full production checklist covering environment configuration, static files, gunicorn, and the Azure App Service path.

---

## Screenshots

<!--
  Drop screenshots into docs/screenshots/ and reference them here, e.g.:

  | Dashboard | Investments | Tax planner |
  |-----------|-------------|-------------|
  | ![Dashboard](docs/screenshots/dashboard.png) | ![Investments](docs/screenshots/investments.png) | ![Tax](docs/screenshots/tax.png) |
-->

_Add screenshots of the dashboard, investment tracker, cashflow diagram, and tax planner here to showcase the UI._

---

## License

Released under the [MIT License](LICENSE).

<div align="center">

**Built with Django & React** · *Finventory*

</div>
