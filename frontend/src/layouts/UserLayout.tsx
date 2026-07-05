import { useEffect, useState } from 'react'
import { Outlet, useLocation } from 'react-router'
import { Sidebar } from './Sidebar.tsx'
import { Header } from './Header.tsx'
import { MobileNavDrawer } from './MobileNavDrawer.tsx'

/**
 * Layout for all authenticated user routes (everything under ``/``
 * except ``/admin/*`` and the public auth pages).
 *
 * Responsive strategy:
 *
 * - **Desktop (≥ lg / 1024 px)**: the ``Sidebar`` is always visible,
 *   fixed at the left edge, and the hamburger button is hidden.
 *   Exactly the same layout users had before this refactor.
 *
 * - **Mobile + tablet (< lg)**: the desktop sidebar is hidden via
 *   ``hidden lg:flex``. The ``Header`` exposes a hamburger button
 *   wired to local ``mobileNavOpen`` state. Opening it mounts the
 *   ``MobileNavDrawer`` (Radix Dialog from the left) containing the
 *   SAME ``Sidebar`` component, just rendered without the ``hidden``
 *   class so it's visible inside the drawer portal.
 *
 * The drawer is auto-closed on every route change by the effect
 * below, so tapping a nav link navigates AND dismisses the drawer in
 * one gesture.
 */
export function UserLayout() {
  const [mobileNavOpen, setMobileNavOpen] = useState(false)
  const location = useLocation()

  // Auto-close the drawer whenever the route changes. Catches
  // sidebar clicks, deep links, browser back/forward — anything that
  // mutates the pathname.
  useEffect(() => {
    setMobileNavOpen(false)
  }, [location.pathname])

  return (
    <div className="flex h-screen overflow-hidden">
      {/* Desktop sidebar — hidden below lg, always rendered so
          Tailwind's display:none keeps it out of mobile layout. */}
      <Sidebar className="hidden shrink-0 lg:flex" />

      {/* Mobile drawer — only mounts its children when open. */}
      <MobileNavDrawer open={mobileNavOpen} onOpenChange={setMobileNavOpen}>
        <Sidebar onNavigate={() => setMobileNavOpen(false)} />
      </MobileNavDrawer>

      {/* Content column. ``min-w-0`` is critical: without it, any
          child with long content (e.g. a wide DataTable) forces the
          flex column wider than the viewport and reintroduces
          horizontal scroll. */}
      <div className="flex min-w-0 flex-1 flex-col overflow-hidden">
        <Header onMenuClick={() => setMobileNavOpen(true)} />
        <main className="flex-1 overflow-y-auto bg-gray-50">
          <Outlet />
        </main>
      </div>
    </div>
  )
}
