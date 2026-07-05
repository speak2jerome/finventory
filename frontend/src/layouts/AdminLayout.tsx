import { useEffect, useState } from 'react'
import { Outlet, useLocation } from 'react-router'
import { AdminSidebar } from './AdminSidebar.tsx'
import { Header } from './Header.tsx'
import { MobileNavDrawer } from './MobileNavDrawer.tsx'

/**
 * Layout for all admin routes (``/admin/*``).
 *
 * Mirrors ``UserLayout.tsx`` exactly, just with ``AdminSidebar`` as
 * the nav content. See that file for the full responsive strategy.
 */
export function AdminLayout() {
  const [mobileNavOpen, setMobileNavOpen] = useState(false)
  const location = useLocation()

  // Auto-close the drawer on route change.
  useEffect(() => {
    setMobileNavOpen(false)
  }, [location.pathname])

  return (
    <div className="flex h-screen overflow-hidden">
      {/* Desktop sidebar — hidden below lg. */}
      <AdminSidebar className="hidden shrink-0 lg:flex" />

      {/* Mobile drawer. */}
      <MobileNavDrawer open={mobileNavOpen} onOpenChange={setMobileNavOpen}>
        <AdminSidebar onNavigate={() => setMobileNavOpen(false)} />
      </MobileNavDrawer>

      <div className="flex min-w-0 flex-1 flex-col overflow-hidden">
        <Header onMenuClick={() => setMobileNavOpen(true)} />
        <main className="flex-1 overflow-y-auto bg-gray-50">
          <Outlet />
        </main>
      </div>
    </div>
  )
}
