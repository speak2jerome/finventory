import { createBrowserRouter, Navigate } from 'react-router'
import { lazy, Suspense, type ComponentType } from 'react'
import { UserLayout } from '@/layouts/UserLayout.tsx'
import { AdminLayout } from '@/layouts/AdminLayout.tsx'
import { PublicLayout } from '@/layouts/PublicLayout.tsx'
import { ProtectedRoute } from '@/components/auth/ProtectedRoute.tsx'
import { PublicOnlyRoute } from '@/components/auth/PublicOnlyRoute.tsx'
import { AdminRoute } from '@/components/auth/AdminRoute.tsx'
import { FeatureGate } from '@/components/auth/FeatureGate.tsx'
import { ErrorBoundary } from '@/components/ui/ErrorBoundary.tsx'

// Auth pages (eagerly loaded - needed immediately)
import { LoginPage } from '@/pages/auth/LoginPage.tsx'
import { RegisterPage } from '@/pages/auth/RegisterPage.tsx'
import { ForgotPasswordPage } from '@/pages/auth/ForgotPasswordPage.tsx'
import { ResetPasswordPage } from '@/pages/auth/ResetPasswordPage.tsx'
import { AcceptTermsPage } from '@/pages/auth/AcceptTermsPage.tsx'

// Lazy wrapper
function lazyPage(importFn: () => Promise<{ [key: string]: ComponentType }>, name: string) {
  const Component = lazy(() => importFn().then((mod) => ({ default: (mod as Record<string, ComponentType>)[name] })))
  return (
    <Suspense
      fallback={
        <div className="flex h-64 items-center justify-center">
          <div className="h-8 w-8 animate-spin rounded-full border-4 border-primary-500 border-t-transparent" />
        </div>
      }
    >
      <Component />
    </Suspense>
  )
}

// Placeholder for detail pages not yet built
function PlaceholderPage({ title }: { title: string }) {
  return (
    <div className="page-container">
      <div className="page-header">
        <h1 className="page-title">{title}</h1>
        <p className="page-description">This page is under construction.</p>
      </div>
    </div>
  )
}

export const router = createBrowserRouter([
  // Public routes
  {
    element: <PublicOnlyRoute />,
    children: [
      {
        element: (
          <ErrorBoundary>
            <PublicLayout />
          </ErrorBoundary>
        ),
        children: [
          { path: '/login', element: <LoginPage /> },
          { path: '/register', element: <RegisterPage /> },
          { path: '/forgot-password', element: <ForgotPasswordPage /> },
          { path: '/reset-password', element: <ResetPasswordPage /> },
        ],
      },
    ],
  },

  // Protected user routes
  {
    element: <ProtectedRoute />,
    children: [
      { path: '/change-password', element: lazyPage(() => import('@/pages/auth/ForceChangePasswordPage.tsx'), 'ForceChangePasswordPage') },
      // /accept-terms is rendered inside the public layout (centered
      // card) instead of UserLayout, since the user has not yet been
      // granted full access to the app.
      {
        path: '/accept-terms',
        element: (
          <ErrorBoundary>
            <PublicLayout />
          </ErrorBoundary>
        ),
        children: [{ index: true, element: <AcceptTermsPage /> }],
      },
      {
        element: (
          <ErrorBoundary>
            <UserLayout />
          </ErrorBoundary>
        ),
        children: [
          // Always-on routes (no feature gate)
          { path: '/dashboard', element: lazyPage(() => import('@/pages/dashboard/DashboardPage.tsx'), 'DashboardPage') },
          { path: '/transactions', element: lazyPage(() => import('@/pages/transactions/TransactionsPage.tsx'), 'TransactionsPage') },
          { path: '/accounts', element: lazyPage(() => import('@/pages/accounts/AccountsPage.tsx'), 'AccountsPage') },
          { path: '/accounts/:id', element: <PlaceholderPage title="Account Detail" /> },
          { path: '/categories', element: lazyPage(() => import('@/pages/categories/CategoriesPage.tsx'), 'CategoriesPage') },
          { path: '/approvals', element: lazyPage(() => import('@/pages/approvals/ApprovalsPage.tsx'), 'ApprovalsPage') },
          { path: '/wealth', element: lazyPage(() => import('@/pages/wealth/WealthPage.tsx'), 'WealthPage') },
          { path: '/archive', element: lazyPage(() => import('@/pages/archive/ArchivePage.tsx'), 'ArchivePage') },
          { path: '/notifications', element: lazyPage(() => import('@/pages/notifications/NotificationsPage.tsx'), 'NotificationsPage') },
          { path: '/settings', element: lazyPage(() => import('@/pages/settings/SettingsPage.tsx'), 'SettingsPage') },

          // Feature-gated routes — each FeatureGate renders its child
          // routes only when the user has the feature, otherwise it
          // shows a friendly FeatureLockedPage at the same URL.
          {
            element: <FeatureGate feature="recurring" label="Recurring" description="Schedule and track recurring transactions like salary, EMIs, and bills." />,
            children: [
              { path: '/recurring', element: lazyPage(() => import('@/pages/recurring/RecurringPage.tsx'), 'RecurringPage') },
            ],
          },
          {
            element: <FeatureGate feature="investments" label="Investments" description="Track stocks, mutual funds, SIPs, fixed deposits, and other holdings." />,
            children: [
              { path: '/investments', element: lazyPage(() => import('@/pages/investments/InvestmentsPage.tsx'), 'InvestmentsPage') },
              { path: '/investments/:id', element: lazyPage(() => import('@/pages/investments/InvestmentDetailPage.tsx'), 'InvestmentDetailPage') },
            ],
          },
          {
            element: <FeatureGate feature="liabilities" label="Liabilities" description="Manage loans, credit cards, EMIs, and payoff schedules." />,
            children: [
              { path: '/liabilities', element: lazyPage(() => import('@/pages/liabilities/LiabilitiesPage.tsx'), 'LiabilitiesPage') },
              { path: '/liabilities/:id', element: lazyPage(() => import('@/pages/liabilities/LiabilityDetailPage.tsx'), 'LiabilityDetailPage') },
            ],
          },
          {
            element: <FeatureGate feature="goals" label="Goals" description="Set savings goals, link them to accounts, and track your progress." />,
            children: [
              { path: '/goals', element: lazyPage(() => import('@/pages/goals/GoalsPage.tsx'), 'GoalsPage') },
            ],
          },
          {
            element: <FeatureGate feature="calendar" label="Calendar" description="See upcoming bills, EMIs, and recurring events on a calendar view." />,
            children: [
              { path: '/calendar', element: lazyPage(() => import('@/pages/calendar/CalendarPage.tsx'), 'CalendarPage') },
            ],
          },
          {
            element: <FeatureGate feature="reports" label="Reports" description="View detailed financial reports and export them." />,
            children: [
              { path: '/reports', element: lazyPage(() => import('@/pages/reports/ReportsPage.tsx'), 'ReportsPage') },
            ],
          },
          {
            element: <FeatureGate feature="calculators" label="Calculators" description="Use built-in financial calculators for loans, SIPs, and tax." />,
            children: [
              { path: '/calculators', element: lazyPage(() => import('@/pages/calculators/CalculatorsPage.tsx'), 'CalculatorsPage') },
            ],
          },
          {
            element: <FeatureGate feature="cashflow" label="Cashflow" description="Visualise where your money flows in and out each month." />,
            children: [
              { path: '/cashflow', element: lazyPage(() => import('@/pages/cashflow/CashflowDiagramPage.tsx'), 'CashflowDiagramPage') },
            ],
          },
        ],
      },
    ],
  },

  // Admin routes
  {
    element: <AdminRoute />,
    children: [
      {
        element: (
          <ErrorBoundary>
            <AdminLayout />
          </ErrorBoundary>
        ),
        children: [
          { path: '/admin', element: lazyPage(() => import('@/pages/admin/AdminDashboardPage.tsx'), 'AdminDashboardPage') },
          { path: '/admin/users', element: lazyPage(() => import('@/pages/admin/AdminUsersPage.tsx'), 'AdminUsersPage') },
          { path: '/admin/users/:id', element: lazyPage(() => import('@/pages/admin/AdminUserDetailPage.tsx'), 'AdminUserDetailPage') },
          { path: '/admin/audit', element: lazyPage(() => import('@/pages/admin/AuditLogsPage.tsx'), 'AuditLogsPage') },
          { path: '/admin/backups', element: lazyPage(() => import('@/pages/admin/AdminBackupsPage.tsx'), 'AdminBackupsPage') },
          { path: '/admin/db-console', element: lazyPage(() => import('@/pages/admin/AdminDBConsolePage.tsx'), 'AdminDBConsolePage') },
          { path: '/admin/settings', element: lazyPage(() => import('@/pages/admin/AdminSettingsPage.tsx'), 'AdminSettingsPage') },
        ],
      },
    ],
  },

  // Redirects
  { path: '/', element: <Navigate to="/dashboard" replace /> },
  { path: '*', element: <Navigate to="/dashboard" replace /> },
])
