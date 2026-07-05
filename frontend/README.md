# Finventory — Frontend (React 19 + TypeScript)

The single-page app for **Finventory**, a personal-finance platform for the Indian market. See the [root README](../README.md) for the full project overview.

## Stack

React 19 · TypeScript 5.9 · Vite 8 · Tailwind CSS 4 · TanStack Query 5 · React Router 7 · React Hook Form · Zod · Recharts · Radix UI · CodeMirror

## Quick start

```bash
npm install
npm run dev        # http://localhost:5173
```

The dev server proxies `/api` → `http://127.0.0.1:8000`, so start the [backend](../backend/README.md) alongside it.

```bash
npm run build      # type-check (tsc -b) + production build
npm run preview    # preview the production build
npm run lint       # ESLint (TypeScript strict)
```

## Architecture

- **Routing** — React Router 7 data-router with nested public / protected-user / admin layout trees. All non-auth pages are lazy-loaded (`React.lazy` + `Suspense`); every layout is wrapped in an `ErrorBoundary`.
- **Auth** — `AuthContext` bootstraps tokens on load and exposes login / logout / multi-step signup. The Axios client attaches the Bearer token and performs **single-flight JWT refresh** (a shared promise so concurrent 401s await one refresh) before replaying the original request.
- **Access control** — composable route guards (`ProtectedRoute`, `AdminRoute`, `PublicOnlyRoute`) plus a per-feature `FeatureGate` that renders a friendly locked page instead of breaking. `ProtectedRoute` also enforces the must-change-password and terms-of-service gates.
- **Data layer** — TanStack Query with a hierarchical `queryKeys` factory, per-domain hooks, and cross-entity cache invalidation (e.g. creating a transaction invalidates both `transactions` and `accounts`).
- **Forms** — React Hook Form + Zod. A schema-driven `MetadataFormFields` renderer builds type-specific inputs from field-definition maps that mirror the backend metadata schemas, keeping 22 investment / 11 liability / 9 goal / recurring forms in lockstep with the server.
- **UI** — a Radix + Tailwind component kit (`Dialog`, `Select`, `Tabs`, `Toast`, `Tooltip`, `DataTable<T>`, `KPICard`, charts) and Recharts visualizations including a custom Sankey money-flow diagram.

## Structure

```
src/
├── pages/          # 41 route pages (dashboard, transactions, investments, admin, calculators…)
├── components/     # ui/ · form/ · charts/ · data/ · domain/ · instruments/ · admin/ · auth/
├── layouts/        # user, admin, and public shells
├── contexts/       # AuthContext
├── hooks/          # per-domain data hooks (useAccounts, useTransactions, …)
├── lib/            # api client + endpoints, queryKeys, formatters, permissions, cn()
├── schemas/        # Zod metadata schemas (mirror the backend)
├── routes/         # nested, guarded router
└── types/          # shared TypeScript types
```
