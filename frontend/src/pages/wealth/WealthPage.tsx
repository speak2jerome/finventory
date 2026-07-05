import { AlertTriangle, Lightbulb, TrendingUp, TrendingDown, Wallet } from 'lucide-react'
import { Card, CardHeader, CardTitle } from '@/components/ui/Card.tsx'
import { Badge } from '@/components/ui/Badge.tsx'
import { Skeleton } from '@/components/ui/Skeleton.tsx'
import { ProgressBar } from '@/components/ui/ProgressBar.tsx'
import { KPICard } from '@/components/data/KPICard.tsx'
import { NetWorthChart } from '@/components/charts/NetWorthChart.tsx'
import { AllocationDonut } from '@/components/charts/AllocationDonut.tsx'
import { useNetWorth, useNetWorthHistory, useHealthScore } from '@/hooks/useDashboard.ts'
import { formatCurrency, formatDate } from '@/lib/formatters.ts'
import { useQuery } from '@tanstack/react-query'
import { queryKeys } from '@/lib/queryKeys.ts'
import { wealthApi } from '@/lib/api/endpoints/wealth.ts'

function HealthScoreCard() {
  const { data, isLoading } = useHealthScore()

  if (isLoading) return <Skeleton className="h-[250px] rounded-xl" />
  if (!data) return null

  const score = data.overall_score
  const scoreColor = score >= 80 ? 'success' : score >= 60 ? 'accent' : score >= 40 ? 'warning' : 'danger'

  return (
    <Card>
      <CardHeader>
        <CardTitle>Financial Health</CardTitle>
        <Badge variant={scoreColor === 'success' ? 'success' : scoreColor === 'warning' ? 'warning' : 'info'}>
          {score}/100
        </Badge>
      </CardHeader>
      <div className="flex flex-col items-center mb-6">
        <div className={`text-5xl font-bold mb-2 ${scoreColor === 'success' ? 'text-success-600' : scoreColor === 'accent' ? 'text-accent-600' : scoreColor === 'warning' ? 'text-warning-600' : 'text-danger-600'}`}>{score}</div>
        <p className="text-sm text-gray-500">Overall Score</p>
      </div>
      <div className="space-y-3">
        <div>
          <div className="flex justify-between text-xs mb-1">
            <span className="text-gray-600">Net Worth</span>
            <span>{data.components.net_worth_score}/25</span>
          </div>
          <ProgressBar value={data.components.net_worth_score} max={25} color="primary" />
        </div>
        <div>
          <div className="flex justify-between text-xs mb-1">
            <span className="text-gray-600">Debt Ratio</span>
            <span>{data.components.debt_ratio_score}/25</span>
          </div>
          <ProgressBar value={data.components.debt_ratio_score} max={25} color="accent" />
        </div>
        <div>
          <div className="flex justify-between text-xs mb-1">
            <span className="text-gray-600">Savings Rate</span>
            <span>{data.components.savings_rate_score}/25</span>
          </div>
          <ProgressBar value={data.components.savings_rate_score} max={25} color="success" />
        </div>
        <div>
          <div className="flex justify-between text-xs mb-1">
            <span className="text-gray-600">Emergency Fund</span>
            <span>{data.components.emergency_fund_score}/25</span>
          </div>
          <ProgressBar value={data.components.emergency_fund_score} max={25} color="warning" />
        </div>
      </div>
    </Card>
  )
}

function RecommendationsCard() {
  const { data, isLoading } = useQuery({
    queryKey: queryKeys.wealth.recommendations(),
    queryFn: () => wealthApi.getRecommendations(),
  })

  if (isLoading) return <Skeleton className="h-[200px] rounded-xl" />
  if (!data || data.length === 0) return null

  const priorityIcon = { high: AlertTriangle, medium: Lightbulb, low: Lightbulb }
  const priorityColor = { high: 'text-danger-600', medium: 'text-warning-600', low: 'text-primary-600' }

  return (
    <Card>
      <CardHeader>
        <CardTitle>Recommendations</CardTitle>
      </CardHeader>
      <div className="space-y-3">
        {data.map((rec, i) => {
          const Icon = priorityIcon[rec.priority] || Lightbulb
          return (
            <div key={i} className="flex gap-3 rounded-lg border border-gray-100 p-3">
              <Icon className={`h-5 w-5 shrink-0 mt-0.5 ${priorityColor[rec.priority] || 'text-gray-500'}`} />
              <div>
                <p className="text-sm font-medium text-gray-900">{rec.title}</p>
                <p className="text-xs text-gray-500">{rec.description}</p>
              </div>
            </div>
          )
        })}
      </div>
    </Card>
  )
}

export function WealthPage() {
  const { data: netWorth, isLoading: nwLoading } = useNetWorth()
  const { data: history, isLoading: histLoading } = useNetWorthHistory()

  const chartData = history?.length
    ? history.map((s: { date: string; net_worth: string; total_assets: string; total_liabilities: string }) => ({
        date: formatDate(s.date),
        net_worth: parseFloat(s.net_worth) || 0,
        assets: parseFloat(s.total_assets) || 0,
        liabilities: parseFloat(s.total_liabilities) || 0,
      }))
    : []

  // Build allocation from net worth data
  const allocationData = netWorth ? [
    ...(netWorth.accounts?.map((a) => ({ name: a.name, value: parseFloat(a.balance), color: '#3b82f6' })) ?? []),
    ...(netWorth.investments?.map((i) => ({ name: i.name, value: parseFloat(i.current_value), color: '#22c55e' })) ?? []),
  ].filter((d) => d.value > 0) : []

  return (
    <div className="page-container">
      <div className="page-header">
        <h1 className="page-title">Wealth Overview</h1>
        <p className="page-description">Your complete financial picture</p>
      </div>

      {/* Net Worth Hero */}
      <div className="mb-6 grid grid-cols-1 gap-4 sm:grid-cols-3">
        {nwLoading ? (
          Array.from({ length: 3 }).map((_, i) => <Skeleton key={i} className="h-[120px] rounded-xl" />)
        ) : (
          <>
            <KPICard title="Total Assets" value={formatCurrency(netWorth?.total_assets ?? 0)} icon={TrendingUp} iconColor="text-success-600" iconBg="bg-success-50" />
            <KPICard title="Total Liabilities" value={formatCurrency(netWorth?.total_liabilities ?? 0)} icon={TrendingDown} iconColor="text-danger-600" iconBg="bg-danger-50" />
            <KPICard title="Net Worth" value={formatCurrency(netWorth?.net_worth ?? 0)} icon={Wallet} iconColor="text-primary-600" iconBg="bg-primary-50" />
          </>
        )}
      </div>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
        {/* Net Worth Trend */}
        <div className="lg:col-span-2">
          <Card>
            <CardHeader>
              <CardTitle>Net Worth Trend</CardTitle>
            </CardHeader>
            {histLoading ? (
              <Skeleton className="h-[300px]" />
            ) : chartData.length > 0 ? (
              <NetWorthChart data={chartData} height={300} />
            ) : (
              <p className="py-12 text-center text-sm text-gray-500">No historical data yet. Net worth snapshots are taken daily.</p>
            )}
          </Card>
        </div>

        {/* Health Score */}
        <HealthScoreCard />
      </div>

      <div className="mt-6 grid grid-cols-1 gap-6 lg:grid-cols-2">
        {/* Allocation */}
        {allocationData.length > 0 && (
          <Card>
            <CardHeader>
              <CardTitle>Asset Allocation</CardTitle>
            </CardHeader>
            <AllocationDonut data={allocationData} height={280} />
          </Card>
        )}

        {/* Recommendations */}
        <RecommendationsCard />
      </div>
    </div>
  )
}
