import { Users, ArrowLeftRight, Wallet, RefreshCw, TrendingUp } from 'lucide-react'
import { KPICard } from '@/components/data/KPICard.tsx'
import { Skeleton } from '@/components/ui/Skeleton.tsx'
import { useQuery } from '@tanstack/react-query'
import { queryKeys } from '@/lib/queryKeys.ts'
import { adminApi } from '@/lib/api/endpoints/admin.ts'

export function AdminDashboardPage() {
  const { data, isLoading } = useQuery({
    queryKey: queryKeys.admin.dashboard(),
    queryFn: () => adminApi.dashboard(),
  })

  if (isLoading) {
    return (
      <div className="page-container">
        <div className="page-header">
          <h1 className="page-title">Admin Dashboard</h1>
        </div>
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {Array.from({ length: 6 }).map((_, i) => (
            <Skeleton key={i} className="h-[120px] rounded-xl" />
          ))}
        </div>
      </div>
    )
  }

  return (
    <div className="page-container">
      <div className="page-header">
        <h1 className="page-title">Admin Dashboard</h1>
        <p className="page-description">Platform overview and statistics</p>
      </div>

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
        <KPICard title="Total Users" value={String(data?.total_users ?? 0)} icon={Users} iconColor="text-primary-600" iconBg="bg-primary-50" />
        <KPICard title="Active Users" value={String(data?.active_users ?? 0)} icon={Users} iconColor="text-success-600" iconBg="bg-success-50" />
        <KPICard title="Total Transactions" value={String(data?.total_transactions ?? 0)} icon={ArrowLeftRight} iconColor="text-accent-600" iconBg="bg-accent-50" />
        <KPICard title="Total Accounts" value={String(data?.total_accounts ?? 0)} icon={Wallet} iconColor="text-blue-600" iconBg="bg-blue-50" />
        <KPICard title="Recurring Rules" value={String(data?.total_recurring_rules ?? 0)} icon={RefreshCw} iconColor="text-purple-600" iconBg="bg-purple-50" />
        <KPICard title="Investments" value={String(data?.total_investments ?? 0)} icon={TrendingUp} iconColor="text-green-600" iconBg="bg-green-50" />
      </div>
    </div>
  )
}
