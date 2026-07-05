import { Navigate, Outlet, useLocation } from 'react-router'
import { useAuth } from '@/contexts/AuthContext.tsx'

export function ProtectedRoute() {
  const { user, isAuthenticated, isLoading } = useAuth()
  const location = useLocation()

  if (isLoading) {
    return (
      <div className="flex h-screen items-center justify-center">
        <div className="h-8 w-8 animate-spin rounded-full border-4 border-primary-500 border-t-transparent" />
      </div>
    )
  }

  if (!isAuthenticated) {
    return <Navigate to="/login" state={{ from: location }} replace />
  }

  if (user?.must_change_password && location.pathname !== '/change-password') {
    return <Navigate to="/change-password" replace />
  }

  // Terms of Service gate: a user who has not yet accepted the current
  // version of the Terms must do so before reaching the dashboard or
  // any other authenticated page. The /accept-terms route itself is
  // exempt so we don't loop. Logout is allowed via the AcceptTermsPage's
  // "Decline and sign out" button, which clears state and redirects.
  if (user && user.terms_accepted === false && location.pathname !== '/accept-terms') {
    return <Navigate to="/accept-terms" replace />
  }

  return <Outlet />
}
