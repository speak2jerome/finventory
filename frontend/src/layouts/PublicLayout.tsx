import { Outlet } from 'react-router'

/**
 * Public layout — used for unauthenticated routes like /login,
 * /register, /forgot-password, /reset-password, /accept-terms.
 *
 * The container is intentionally minimal: it just provides a
 * full-height scrollable region. Each public page is responsible
 * for its own layout (e.g. the login page renders the split
 * marketing-panel + form layout itself).
 */
export function PublicLayout() {
  return (
    <div className="min-h-screen bg-gray-50">
      <Outlet />
    </div>
  )
}
