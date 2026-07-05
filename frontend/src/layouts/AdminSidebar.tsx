import { NavLink } from 'react-router'
import {
  ArrowLeft,
  Database,
  FileText,
  HardDrive,
  LayoutDashboard,
  Settings,
  Users,
  type LucideIcon,
} from 'lucide-react'
import { cn } from '@/lib/cn.ts'

interface AdminNavItem {
  label: string
  path: string
  icon: LucideIcon
  end?: boolean
}

const adminNav: AdminNavItem[] = [
  { label: 'Dashboard', path: '/admin', icon: LayoutDashboard, end: true },
  { label: 'Users', path: '/admin/users', icon: Users },
  { label: 'Audit Logs', path: '/admin/audit', icon: FileText },
  { label: 'Backups', path: '/admin/backups', icon: HardDrive },
  { label: 'DB Console', path: '/admin/db-console', icon: Database },
  { label: 'Settings', path: '/admin/settings', icon: Settings },
]

interface AdminSidebarProps {
  /**
   * Extra classes applied to the outer ``<aside>``. The layout uses
   * this to either hide the sidebar below ``lg`` (desktop only) or
   * leave it fully visible inside the MobileNavDrawer.
   */
  className?: string
  /**
   * Called whenever the user clicks a nav link. The layout uses this
   * to close the mobile drawer after navigation.
   */
  onNavigate?: () => void
}

/**
 * Admin-mode sidebar. Extracted from ``AdminLayout.tsx`` so the same
 * component can be rendered as a fixed desktop sidebar AND inside the
 * mobile nav drawer, matching the pattern used by ``Sidebar.tsx``.
 */
export function AdminSidebar({ className, onNavigate }: AdminSidebarProps) {
  return (
    <aside className={cn('flex h-full w-64 flex-col bg-sidebar', className)}>
      <div className="flex h-16 items-center gap-2 px-4">
        <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-accent-500 text-white font-bold text-lg">
          F
        </div>
        <div className="leading-tight">
          <div className="text-lg font-bold text-white">Finventory</div>
          <div className="text-[10px] uppercase tracking-wider text-sidebar-text/60">
            Admin · by ZynxTech
          </div>
        </div>
      </div>

      <div className="flex-1 overflow-y-auto px-2 py-4">
        <nav className="space-y-0.5">
          {adminNav.map((item) => (
            <NavLink
              key={item.path}
              to={item.path}
              end={item.end}
              onClick={onNavigate}
              className={({ isActive }) =>
                cn(
                  'flex items-center gap-3 rounded-lg px-3 py-2 text-sm font-medium transition-colors',
                  isActive
                    ? 'bg-sidebar-active text-sidebar-text-active'
                    : 'text-sidebar-text hover:bg-sidebar-hover hover:text-sidebar-text-active'
                )
              }
            >
              <item.icon className="h-5 w-5 shrink-0" />
              {item.label}
            </NavLink>
          ))}
        </nav>

        <div className="mt-8">
          <NavLink
            to="/dashboard"
            onClick={onNavigate}
            className="flex items-center gap-3 rounded-lg px-3 py-2 text-sm font-medium text-sidebar-text hover:bg-sidebar-hover hover:text-sidebar-text-active transition-colors"
          >
            <ArrowLeft className="h-5 w-5 shrink-0" />
            Back to App
          </NavLink>
        </div>
      </div>
    </aside>
  )
}
