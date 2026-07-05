import { useState } from 'react'
import { BarChart3, PieChart, TrendingUp, DollarSign, Wallet } from 'lucide-react'
import { Card, CardHeader, CardTitle } from '@/components/ui/Card.tsx'
import { Input } from '@/components/ui/Input.tsx'
import { Skeleton } from '@/components/ui/Skeleton.tsx'
import { EmptyState } from '@/components/ui/EmptyState.tsx'
import { Tabs, TabsList, TabsTrigger, TabsContent } from '@/components/ui/Tabs.tsx'
import { CashflowChart } from '@/components/charts/CashflowChart.tsx'
import { AllocationDonut } from '@/components/charts/AllocationDonut.tsx'
import { NetWorthChart } from '@/components/charts/NetWorthChart.tsx'
import { useQuery } from '@tanstack/react-query'
import { queryKeys } from '@/lib/queryKeys.ts'
import { reportsApi } from '@/lib/api/endpoints/reports.ts'
import { wealthApi } from '@/lib/api/endpoints/wealth.ts'
import { formatCurrency } from '@/lib/formatters.ts'

const CATEGORY_COLORS = ['#3b82f6', '#22c55e', '#f59e0b', '#ef4444', '#8b5cf6', '#14b8a6', '#f97316', '#6366f1', '#ec4899', '#64748b']

interface CashFlowData {
  total_income: number
  total_expenses: number
  net_savings: number
  savings_rate: number
  income_breakdown: Array<{ category: string; amount: number; percentage: number }>
  expense_breakdown: Array<{ category: string; amount: number; percentage: number }>
}

export function ReportsPage() {
  const [dateRange, setDateRange] = useState({
    start_date: new Date(new Date().getFullYear(), 0, 1).toISOString().split('T')[0],
    end_date: new Date().toISOString().split('T')[0],
  })

  const { data: incomeVsExpense, isLoading: iveLoading } = useQuery({
    queryKey: queryKeys.reports.incomeVsExpense(dateRange),
    queryFn: () => reportsApi.incomeVsExpense(dateRange),
  })

  const { data: spendingByCategory, isLoading: sbcLoading } = useQuery({
    queryKey: queryKeys.reports.spendingByCategory(dateRange),
    queryFn: () => reportsApi.spendingByCategory(dateRange),
  })

  const { data: incomeByCategory, isLoading: ibcLoading } = useQuery({
    queryKey: queryKeys.reports.incomeByCategory(dateRange),
    queryFn: () => reportsApi.incomeByCategory(dateRange),
  })

  const { data: cashFlow, isLoading: cfLoading } = useQuery<CashFlowData>({
    queryKey: queryKeys.reports.cashFlow(dateRange),
    queryFn: () => reportsApi.cashFlow(dateRange),
  })

  const { data: wealthHistory, isLoading: whLoading } = useQuery({
    queryKey: queryKeys.wealth.history(dateRange),
    queryFn: () => wealthApi.getHistory(dateRange),
  })

  // Transform wealth history for NetWorthChart
  const netWorthData = Array.isArray(wealthHistory)
    ? wealthHistory.map((snap) => ({
        date: snap.date,
        net_worth: parseFloat(snap.net_worth) || 0,
        assets: parseFloat(snap.total_assets) || 0,
        liabilities: parseFloat(snap.total_liabilities) || 0,
      }))
    : []

  // Transform income vs expense for chart
  const cashflowData = Array.isArray(incomeVsExpense)
    ? incomeVsExpense.map((item: { month: string; income: string; expenses: string }) => ({
        month: item.month,
        income: parseFloat(item.income) || 0,
        expenses: parseFloat(item.expenses) || 0,
      }))
    : []

  // Transform spending by category for donut
  const categoryData = Array.isArray(spendingByCategory)
    ? spendingByCategory
        .map((item: { category: string; total: string }, i: number) => ({
          name: item.category || 'Uncategorized',
          value: parseFloat(item.total) || 0,
          color: CATEGORY_COLORS[i % CATEGORY_COLORS.length],
        }))
        .filter((d) => d.value > 0)
    : []

  // Transform income by category for donut
  const incomeCategoryData = Array.isArray(incomeByCategory)
    ? incomeByCategory
        .map((item: { category: string; total: string }, i: number) => ({
          name: item.category || 'Uncategorized',
          value: parseFloat(item.total) || 0,
          color: CATEGORY_COLORS[i % CATEGORY_COLORS.length],
        }))
        .filter((d) => d.value > 0)
    : []

  return (
    <div className="page-container">
      <div className="page-header flex items-center justify-between">
        <div>
          <h1 className="page-title">Reports</h1>
          <p className="page-description">Financial insights and analysis</p>
        </div>
        <div className="flex items-center gap-3">
          <Input type="date" value={dateRange.start_date} onChange={(e) => setDateRange((p) => ({ ...p, start_date: e.target.value }))} className="w-36" />
          <span className="text-gray-400">to</span>
          <Input type="date" value={dateRange.end_date} onChange={(e) => setDateRange((p) => ({ ...p, end_date: e.target.value }))} className="w-36" />
        </div>
      </div>

      <Tabs defaultValue="cashflow">
        <TabsList>
          <TabsTrigger value="cashflow">Income vs Expense</TabsTrigger>
          <TabsTrigger value="spending">Spending by Category</TabsTrigger>
          <TabsTrigger value="income-cat">Income by Category</TabsTrigger>
          <TabsTrigger value="flow">Cash Flow</TabsTrigger>
          <TabsTrigger value="net-worth">Net Worth Trend</TabsTrigger>
        </TabsList>

        {/* Tab 1: Income vs Expense */}
        <TabsContent value="cashflow">
          <Card>
            <CardHeader>
              <CardTitle>Income vs Expense</CardTitle>
            </CardHeader>
            {iveLoading ? (
              <Skeleton className="h-[350px]" />
            ) : cashflowData.length > 0 ? (
              <CashflowChart data={cashflowData} height={350} />
            ) : (
              <EmptyState
                icon={<BarChart3 className="h-10 w-10" />}
                title="No income or expense data"
                description="Add transactions in the selected date range to see your income vs expense comparison."
              />
            )}
          </Card>
        </TabsContent>

        {/* Tab 2: Spending by Category */}
        <TabsContent value="spending">
          <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
            <Card>
              <CardHeader>
                <CardTitle>Spending by Category</CardTitle>
              </CardHeader>
              {sbcLoading ? (
                <Skeleton className="h-[300px]" />
              ) : categoryData.length > 0 ? (
                <AllocationDonut data={categoryData} height={300} />
              ) : (
                <EmptyState
                  icon={<PieChart className="h-10 w-10" />}
                  title="No spending data"
                  description="Record some expenses to see your spending breakdown by category."
                />
              )}
            </Card>
            <Card>
              <CardHeader>
                <CardTitle>Top Categories</CardTitle>
              </CardHeader>
              {sbcLoading ? (
                <Skeleton className="h-[300px]" />
              ) : categoryData.length > 0 ? (
                <div className="space-y-2">
                  {categoryData.map((cat, i) => (
                    <div key={i} className="flex items-center justify-between rounded-lg border border-gray-100 p-3">
                      <div className="flex items-center gap-2">
                        <div className="h-3 w-3 rounded-full" style={{ backgroundColor: cat.color }} />
                        <span className="text-sm text-gray-900">{cat.name}</span>
                      </div>
                      <span className="text-sm font-medium text-gray-900">{formatCurrency(cat.value)}</span>
                    </div>
                  ))}
                </div>
              ) : (
                <EmptyState
                  icon={<PieChart className="h-10 w-10" />}
                  title="No categories yet"
                  description="Categories will appear here once you have expense transactions."
                />
              )}
            </Card>
          </div>
        </TabsContent>

        {/* Tab 3: Income by Category */}
        <TabsContent value="income-cat">
          <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
            <Card>
              <CardHeader>
                <CardTitle>Income by Category</CardTitle>
              </CardHeader>
              {ibcLoading ? (
                <Skeleton className="h-[300px]" />
              ) : incomeCategoryData.length > 0 ? (
                <AllocationDonut data={incomeCategoryData} height={300} />
              ) : (
                <EmptyState
                  icon={<TrendingUp className="h-10 w-10" />}
                  title="No income data"
                  description="Record income transactions to see your income breakdown by category."
                />
              )}
            </Card>
            <Card>
              <CardHeader>
                <CardTitle>Top Income Sources</CardTitle>
              </CardHeader>
              {ibcLoading ? (
                <Skeleton className="h-[300px]" />
              ) : incomeCategoryData.length > 0 ? (
                <div className="space-y-2">
                  {incomeCategoryData.map((cat, i) => (
                    <div key={i} className="flex items-center justify-between rounded-lg border border-gray-100 p-3">
                      <div className="flex items-center gap-2">
                        <div className="h-3 w-3 rounded-full" style={{ backgroundColor: cat.color }} />
                        <span className="text-sm text-gray-900">{cat.name}</span>
                      </div>
                      <span className="text-sm font-medium text-green-600">{formatCurrency(cat.value)}</span>
                    </div>
                  ))}
                </div>
              ) : (
                <EmptyState
                  icon={<TrendingUp className="h-10 w-10" />}
                  title="No income sources yet"
                  description="Income categories will appear here once you have income transactions."
                />
              )}
            </Card>
          </div>
        </TabsContent>

        {/* Tab 4: Cash Flow */}
        <TabsContent value="flow">
          {cfLoading ? (
            <Skeleton className="h-[400px] rounded-xl" />
          ) : cashFlow ? (
            <div className="space-y-6">
              {/* Summary Cards */}
              <div className="grid grid-cols-2 gap-4 lg:grid-cols-4">
                <Card>
                  <div className="p-4 text-center">
                    <p className="text-xs font-medium text-gray-500">Total Income</p>
                    <p className="mt-1 text-xl font-bold text-green-600">{formatCurrency(cashFlow.total_income)}</p>
                  </div>
                </Card>
                <Card>
                  <div className="p-4 text-center">
                    <p className="text-xs font-medium text-gray-500">Total Expenses</p>
                    <p className="mt-1 text-xl font-bold text-red-600">{formatCurrency(cashFlow.total_expenses)}</p>
                  </div>
                </Card>
                <Card>
                  <div className="p-4 text-center">
                    <p className="text-xs font-medium text-gray-500">Net Savings</p>
                    <p className={`mt-1 text-xl font-bold ${cashFlow.net_savings >= 0 ? 'text-green-600' : 'text-red-600'}`}>
                      {formatCurrency(cashFlow.net_savings)}
                    </p>
                  </div>
                </Card>
                <Card>
                  <div className="p-4 text-center">
                    <p className="text-xs font-medium text-gray-500">Savings Rate</p>
                    <p className={`mt-1 text-xl font-bold ${cashFlow.savings_rate >= 0 ? 'text-green-600' : 'text-red-600'}`}>
                      {(cashFlow.savings_rate ?? 0).toFixed(1)}%
                    </p>
                  </div>
                </Card>
              </div>

              {/* Breakdowns */}
              <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
                {/* Income Breakdown */}
                <Card>
                  <CardHeader>
                    <CardTitle>Income Breakdown</CardTitle>
                  </CardHeader>
                  {cashFlow.income_breakdown && cashFlow.income_breakdown.length > 0 ? (
                    <div className="space-y-3 p-1">
                      {cashFlow.income_breakdown.map((item, i) => (
                        <div key={i} className="px-3">
                          <div className="flex items-center justify-between mb-1">
                            <span className="text-sm text-gray-700">{item.category || 'Uncategorized'}</span>
                            <span className="text-sm font-medium text-green-600">{formatCurrency(item.amount)}</span>
                          </div>
                          <div className="h-2 w-full overflow-hidden rounded-full bg-gray-100">
                            <div
                              className="h-full rounded-full bg-green-500 transition-all"
                              style={{ width: `${Math.min(item.percentage ?? 0, 100)}%` }}
                            />
                          </div>
                          <p className="mt-0.5 text-right text-[10px] text-gray-400">{(item.percentage ?? 0).toFixed(1)}%</p>
                        </div>
                      ))}
                    </div>
                  ) : (
                    <p className="py-8 text-center text-sm text-gray-500">No income entries</p>
                  )}
                </Card>

                {/* Expense Breakdown */}
                <Card>
                  <CardHeader>
                    <CardTitle>Expense Breakdown</CardTitle>
                  </CardHeader>
                  {cashFlow.expense_breakdown && cashFlow.expense_breakdown.length > 0 ? (
                    <div className="space-y-3 p-1">
                      {cashFlow.expense_breakdown.map((item, i) => (
                        <div key={i} className="px-3">
                          <div className="flex items-center justify-between mb-1">
                            <span className="text-sm text-gray-700">{item.category || 'Uncategorized'}</span>
                            <span className="text-sm font-medium text-red-600">{formatCurrency(item.amount)}</span>
                          </div>
                          <div className="h-2 w-full overflow-hidden rounded-full bg-gray-100">
                            <div
                              className="h-full rounded-full bg-red-500 transition-all"
                              style={{ width: `${Math.min(item.percentage ?? 0, 100)}%` }}
                            />
                          </div>
                          <p className="mt-0.5 text-right text-[10px] text-gray-400">{(item.percentage ?? 0).toFixed(1)}%</p>
                        </div>
                      ))}
                    </div>
                  ) : (
                    <p className="py-8 text-center text-sm text-gray-500">No expense entries</p>
                  )}
                </Card>
              </div>
            </div>
          ) : (
            <Card>
              <EmptyState
                icon={<Wallet className="h-10 w-10" />}
                title="No cash flow data"
                description="Add income and expense transactions to see your cash flow statement with savings rate and category breakdowns."
              />
            </Card>
          )}
        </TabsContent>

        {/* Tab 5: Net Worth Trend */}
        <TabsContent value="net-worth">
          <Card>
            <CardHeader>
              <CardTitle>Net Worth Trend</CardTitle>
            </CardHeader>
            {whLoading ? (
              <Skeleton className="h-[350px]" />
            ) : netWorthData.length > 0 ? (
              <NetWorthChart data={netWorthData} height={350} />
            ) : (
              <EmptyState
                icon={<DollarSign className="h-10 w-10" />}
                title="No net worth history"
                description="Net worth snapshots are recorded periodically. Add accounts and track your assets and liabilities to see trends."
              />
            )}
          </Card>
        </TabsContent>
      </Tabs>
    </div>
  )
}
