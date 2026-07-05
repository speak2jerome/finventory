import { NavLink, useLocation } from 'react-router'
import { useAuth } from '@/contexts/AuthContext.tsx'
import {
  LayoutDashboard,
  ArrowLeftRight,
  Wallet,
  Tags,
  RefreshCw,
  CheckSquare,
  TrendingUp,
  CreditCard,
  Target,
  PieChart,
  Archive,
  Calendar,
  BarChart3,
  Bell,
  Settings,
  Shield,
  Calculator,
  GitBranch,
  type LucideIcon,
} from 'lucide-react'
import { cn } from '@/lib/cn.ts'

interface NavItem {
  label: string
  path: string
  icon: LucideIcon
  /**
   * If set, this nav item is hidden when the current user does not
   * have the named feature flag. Items without a ``feature`` are
   * always visible (so Dashboard, Settings, Notifications, etc.
   * never disappear). Admin users always see everything.
   */
  feature?: string
}

const mainNav: NavItem[] = [
  { label: 'Dashboard', path: '/dashboard', icon: LayoutDashboard },
  { label: 'Transactions', path: '/transactions', icon: ArrowLeftRight },
  { label: 'Accounts', path: '/accounts', icon: Wallet },
  { label: 'Categories', path: '/categories', icon: Tags },
]

const financeNav: NavItem[] = [
  { label: 'Recurring', path: '/recurring', icon: RefreshCw, feature: 'recurring' },
  { label: 'Approvals', path: '/approvals', icon: CheckSquare },
  { label: 'Investments', path: '/investments', icon: TrendingUp, feature: 'investments' },
  { label: 'Liabilities', path: '/liabilities', icon: CreditCard, feature: 'liabilities' },
  { label: 'Goals', path: '/goals', icon: Target, feature: 'goals' },
  { label: 'Wealth', path: '/wealth', icon: PieChart },
  { label: 'Archive', path: '/archive', icon: Archive },
]

const toolsNav: NavItem[] = [
  { label: 'Calculators', path: '/calculators', icon: Calculator, feature: 'calculators' },
  { label: 'Cashflow', path: '/cashflow', icon: GitBranch, feature: 'cashflow' },
  { label: 'Calendar', path: '/calendar', icon: Calendar, feature: 'calendar' },
  { label: 'Reports', path: '/reports', icon: BarChart3, feature: 'reports' },
  { label: 'Notifications', path: '/notifications', icon: Bell },
  { label: 'Settings', path: '/settings', icon: Settings },
]

function NavSection({
  title,
  items,
  features,
  isAdmin,
  onNavigate,
}: {
  title: string
  items: NavItem[]
  features: Set<string>
  isAdmin: boolean
  onNavigate?: () => void
}) {
  // Hide nav items the user lacks the feature for. Admins always see
  // everything (matches the backend's get_user_features superuser
  // bypass) so the navigation experience matches the user's actual
  // permissions instead of leading them to dead ends.
  const visible = items.filter((item) => isAdmin || !item.feature || features.has(item.feature))
  if (visible.length === 0) return null

  return (
    <div className="mb-6">
      <p className="mb-2 px-3 text-xs font-semibold uppercase tracking-wider text-sidebar-text/60">
        {title}
      </p>
      <nav className="space-y-0.5">
        {visible.map((item) => (
          <NavLink
            key={item.path}
            to={item.path}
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
    </div>
  )
}

interface SidebarProps {
  /**
   * Extra classes applied to the outer ``<aside>``. The layout uses
   * this to either hide the sidebar below ``lg`` (desktop only) or
   * leave it fully visible inside the MobileNavDrawer.
   */
  className?: string
  /**
   * Called whenever the user clicks a nav link. The layout uses this
   * to close the mobile drawer after navigation. On desktop this is
   * not passed and clicks behave normally.
   */
  onNavigate?: () => void
}

export function Sidebar({ className, onNavigate }: SidebarProps) {
  const location = useLocation()
  const isAdmin = location.pathname.startsWith('/admin')
  const { user } = useAuth()
  const isAdminUser = user?.role === 'admin' || user?.user_group?.slug === 'admin'
  const userFeatures = new Set(user?.features ?? [])

  return (
    <aside className={cn('flex h-full w-64 flex-col bg-sidebar', className)}>
      <div className="flex h-16 items-center gap-2 px-4">
        <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-accent-500 text-white font-bold text-lg">
          F
        </div>
        <div className="leading-tight">
          <div className="text-lg font-bold text-white">Finventory</div>
          <div className="text-[10px] uppercase tracking-wider text-sidebar-text/60">by ZynxTech</div>
        </div>
      </div>

      <div className="flex-1 overflow-y-auto px-2 py-4">
        {/* Admin Panel is pinned at the top so admin users can find it
            instantly. Sidebars often get scrolled past on shorter
            viewports — burying privileged tools at the bottom is a
            classic discoverability bug. */}
        {isAdminUser && (
          <div className="mb-6">
            <p className="mb-2 px-3 text-xs font-semibold uppercase tracking-wider text-sidebar-text/60">
              Admin
            </p>
            <nav>
              <NavLink
                to="/admin"
                onClick={onNavigate}
                className={({ isActive }) =>
                  cn(
                    'flex items-center gap-3 rounded-lg px-3 py-2 text-sm font-medium transition-colors',
                    isActive || isAdmin
                      ? 'bg-sidebar-active text-sidebar-text-active'
                      : 'text-sidebar-text hover:bg-sidebar-hover hover:text-sidebar-text-active'
                  )
                }
              >
                <Shield className="h-5 w-5 shrink-0" />
                Admin Panel
              </NavLink>
            </nav>
          </div>
        )}

        <NavSection title="Overview" items={mainNav} features={userFeatures} isAdmin={isAdminUser} onNavigate={onNavigate} />
        <NavSection title="Finance" items={financeNav} features={userFeatures} isAdmin={isAdminUser} onNavigate={onNavigate} />
        <NavSection title="Tools" items={toolsNav} features={userFeatures} isAdmin={isAdminUser} onNavigate={onNavigate} />
      </div>
    </aside>
  )
}
