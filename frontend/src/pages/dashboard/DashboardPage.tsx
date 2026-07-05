import {
  Wallet,
  TrendingUp,
  TrendingDown,
  ArrowLeftRight,
  Clock,
  PieChart,
} from 'lucide-react'
import { useNavigate } from 'react-router'
import { KPICard } from '@/components/data/KPICard.tsx'
import { CurrencyDisplay } from '@/components/data/CurrencyDisplay.tsx'
import { Card, CardHeader, CardTitle } from '@/components/ui/Card.tsx'
import { Button } from '@/components/ui/Button.tsx'
import { Badge } from '@/components/ui/Badge.tsx'
import { StatusBadge } from '@/components/ui/StatusBadge.tsx'
import { Skeleton } from '@/components/ui/Skeleton.tsx'
import { EmptyState } from '@/components/ui/EmptyState.tsx'
import { CashflowChart } from '@/components/charts/CashflowChart.tsx'
import { NetWorthChart } from '@/components/charts/NetWorthChart.tsx'
import { formatCurrency, formatDate } from '@/lib/formatters.ts'
import {
  useTransactionSummary,
  useAccounts,
  useUpcomingInstances,
  useNetWorth,
  useNetWorthHistory,
} from '@/hooks/useDashboard.ts'

function KPISection() {
  const { data: summary, isLoading: summaryLoading } = useTransactionSummary()
  const { data: netWorth, isLoading: nwLoading } = useNetWorth()

  if (summaryLoading || nwLoading) {
    return (
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {Array.from({ length: 4 }).map((_, i) => (
          <Skeleton key={i} className="h-[120px] rounded-xl" />
        ))}
      </div>
    )
  }

  return (
    <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
      <KPICard
        title="Net Worth"
        value={formatCurrency(netWorth?.net_worth ?? 0)}
        icon={PieChart}
        iconColor="text-primary-600"
        iconBg="bg-primary-50"
      />
      <KPICard
        title="Total Income"
        value={formatCurrency(summary?.total_income ?? 0)}
        icon={TrendingUp}
        iconColor="text-success-600"
        iconBg="bg-success-50"
      />
      <KPICard
        title="Total Expenses"
        value={formatCurrency(summary?.total_expenses ?? 0)}
        icon={TrendingDown}
        iconColor="text-danger-600"
        iconBg="bg-danger-50"
      />
      <KPICard
        title="Net Cashflow"
        value={formatCurrency(summary?.net ?? 0)}
        icon={ArrowLeftRight}
        iconColor="text-accent-600"
        iconBg="bg-accent-50"
      />
    </div>
  )
}

function AccountsWidget() {
  const { data, isLoading } = useAccounts()
  const navigate = useNavigate()

  return (
    <Card>
      <CardHeader>
        <CardTitle>Accounts</CardTitle>
        <Button variant="ghost" size="sm" onClick={() => navigate('/accounts')}>
          View all
        </Button>
      </CardHeader>
      {isLoading ? (
        <div className="space-y-3">
          {Array.from({ length: 3 }).map((_, i) => (
            <Skeleton key={i} className="h-12" />
          ))}
        </div>
      ) : !data?.results?.length ? (
        <EmptyState
          icon={<Wallet className="h-8 w-8" />}
          title="No accounts yet"
          description="Add your first account to get started"
          action={
            <Button size="sm" onClick={() => navigate('/accounts')}>
              Add Account
            </Button>
          }
        />
      ) : (
        <div className="space-y-2">
          {data.results.slice(0, 5).map((account) => (
            <div
              key={account.id}
              className="flex items-center justify-between rounded-lg border border-gray-100 p-3 hover:bg-gray-50 cursor-pointer transition-colors"
              onClick={() => navigate(`/accounts/${account.id}`)}
            >
              <div>
                <p className="text-sm font-medium text-gray-900">{account.name}</p>
                <p className="text-xs text-gray-500 capitalize">{account.account_type.replaceAll('_', ' ')}</p>
              </div>
              <CurrencyDisplay amount={account.balance} size="sm" colorize />
            </div>
          ))}
        </div>
      )}
    </Card>
  )
}

function UpcomingDuesWidget() {
  const { data: instances, isLoading } = useUpcomingInstances()
  const navigate = useNavigate()

  return (
    <Card>
      <CardHeader>
        <CardTitle>Upcoming Dues</CardTitle>
        <Button variant="ghost" size="sm" onClick={() => navigate('/approvals')}>
          View all
        </Button>
      </CardHeader>
      {isLoading ? (
        <div className="space-y-3">
          {Array.from({ length: 3 }).map((_, i) => (
            <Skeleton key={i} className="h-12" />
          ))}
        </div>
      ) : !instances?.length ? (
        <EmptyState
          icon={<Clock className="h-8 w-8" />}
          title="No upcoming dues"
          description="Your recurring items will appear here"
        />
      ) : (
        <div className="space-y-2">
          {instances.slice(0, 5).map((instance) => (
            <div
              key={instance.id}
              className="flex items-center justify-between rounded-lg border border-gray-100 p-3"
            >
              <div>
                <p className="text-sm font-medium text-gray-900">{instance.rule_name}</p>
                <p className="text-xs text-gray-500">{formatDate(instance.scheduled_date)}</p>
              </div>
              <div className="flex items-center gap-2">
                <CurrencyDisplay amount={instance.amount} size="sm" />
                <StatusBadge status={instance.status} />
              </div>
            </div>
          ))}
        </div>
      )}
    </Card>
  )
}

function CashflowWidget() {
  const { data: summary, isLoading } = useTransactionSummary()

  // Build chart data from monthly_breakdown if available
  const chartData = summary?.monthly_breakdown?.length
    ? summary.monthly_breakdown.map((m: { month: string; income: number; expenses: number }) => ({
        month: m.month,
        income: m.income,
        expenses: m.expenses,
      }))
    : []

  return (
    <Card>
      <CardHeader>
        <CardTitle>Cashflow</CardTitle>
        <Badge variant="info">Last 6 months</Badge>
      </CardHeader>
      {isLoading ? (
        <Skeleton className="h-[280px]" />
      ) : chartData.length === 0 ? (
        <EmptyState
          icon={<ArrowLeftRight className="h-8 w-8" />}
          title="No cashflow data"
          description="Add transactions to see your cashflow chart"
        />
      ) : (
        <CashflowChart data={chartData} height={280} />
      )}
    </Card>
  )
}

function NetWorthWidget() {
  const { data: history, isLoading } = useNetWorthHistory()

  const chartData = history?.length
    ? history.map((s: { date: string; net_worth: string; total_assets: string; total_liabilities: string }) => ({
        date: formatDate(s.date),
        net_worth: parseFloat(s.net_worth) || 0,
        assets: parseFloat(s.total_assets) || 0,
        liabilities: parseFloat(s.total_liabilities) || 0,
      }))
    : []

  return (
    <Card>
      <CardHeader>
        <CardTitle>Net Worth Trend</CardTitle>
        <Badge variant="info">6 months</Badge>
      </CardHeader>
      {isLoading ? (
        <Skeleton className="h-[280px]" />
      ) : chartData.length === 0 ? (
        <EmptyState
          icon={<PieChart className="h-8 w-8" />}
          title="No net worth history"
          description="Track your accounts and investments to see trends"
        />
      ) : (
        <NetWorthChart data={chartData} height={280} />
      )}
    </Card>
  )
}

export function DashboardPage() {
  return (
    <div className="page-container">
      <div className="page-header">
        <h1 className="page-title">Dashboard</h1>
        <p className="page-description">Your financial overview at a glance</p>
      </div>

      <div className="space-y-6">
        <KPISection />

        <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
          <CashflowWidget />
          <NetWorthWidget />
        </div>

        <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
          <AccountsWidget />
          <UpcomingDuesWidget />
        </div>
      </div>
    </div>
  )
}
