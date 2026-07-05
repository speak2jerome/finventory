import { useState } from 'react'
import { Sankey, Tooltip, Rectangle, Layer } from 'recharts'
import { useQuery } from '@tanstack/react-query'
import { queryKeys } from '@/lib/queryKeys.ts'
import { reportsApi } from '@/lib/api/endpoints/reports.ts'
import { Card, CardHeader, CardTitle } from '@/components/ui/Card.tsx'
import { Input } from '@/components/ui/Input.tsx'
import { Skeleton } from '@/components/ui/Skeleton.tsx'
import { formatCurrency } from '@/lib/formatters.ts'
import { Workflow } from 'lucide-react'

const NODE_COLORS: Record<string, string> = {
  income: '#22c55e',
  account: '#3b82f6',
  expense: '#ef4444',
  liability: '#f59e0b',
  investment: '#8b5cf6',
}

interface SankeyNode {
  name: string
  type: string
}

interface SankeyLink {
  source: number
  target: number
  value: number
}

interface CashflowData {
  nodes: SankeyNode[]
  links: SankeyLink[]
  summary: {
    total_income: number
    total_expenses: number
    net_savings: number
  }
}

function SankeyNodeComponent({ x, y, width, height, index, payload }: {
  x: number
  y: number
  width: number
  height: number
  index: number
  payload: SankeyNode & { value?: number }
}) {
  const fill = NODE_COLORS[payload.type] ?? '#6b7280'
  return (
    <Layer key={`node-${index}`}>
      <Rectangle x={x} y={y} width={width} height={height} fill={fill} fillOpacity={0.9} />
      {height > 14 && (
        <text
          x={x + width + 6}
          y={y + height / 2}
          textAnchor="start"
          dominantBaseline="middle"
          fontSize={11}
          fill="#374151"
        >
          {payload.name}
        </text>
      )}
    </Layer>
  )
}

export function CashflowDiagramPage() {
  const [dateRange, setDateRange] = useState(() => {
    const end = new Date()
    const start = new Date()
    start.setDate(start.getDate() - 30)
    return {
      start_date: start.toISOString().split('T')[0],
      end_date: end.toISOString().split('T')[0],
    }
  })

  const { data, isLoading } = useQuery<CashflowData>({
    queryKey: queryKeys.reports.cashflowDiagram(dateRange),
    queryFn: () => reportsApi.cashflowDiagram(dateRange),
  })

  const hasData = data && data.nodes.length > 0 && data.links.length > 0

  return (
    <div className="page-container">
      <div className="page-header flex items-center justify-between">
        <div>
          <h1 className="page-title">Cashflow Diagram</h1>
          <p className="page-description">Visualize how money flows through your accounts</p>
        </div>
        <div className="flex items-center gap-3">
          <Input
            type="date"
            value={dateRange.start_date}
            onChange={(e) => setDateRange((p) => ({ ...p, start_date: e.target.value }))}
            className="w-36"
          />
          <span className="text-gray-400">to</span>
          <Input
            type="date"
            value={dateRange.end_date}
            onChange={(e) => setDateRange((p) => ({ ...p, end_date: e.target.value }))}
            className="w-36"
          />
        </div>
      </div>

      {isLoading ? (
        <Skeleton className="h-[500px] rounded-xl" />
      ) : !hasData ? (
        <Card>
          <div className="flex flex-col items-center justify-center py-16 text-center">
            <Workflow className="mb-4 h-12 w-12 text-gray-300" />
            <h3 className="text-base font-semibold text-gray-900">No cashflow data for this period</h3>
            <p className="mt-2 max-w-sm text-sm text-gray-500">
              Add transactions to see how money flows through your accounts. Income, expenses, investments, and loan repayments will all appear here.
            </p>
          </div>
        </Card>
      ) : (
        <>
          <Card>
            <CardHeader>
              <CardTitle>Money Flow</CardTitle>
            </CardHeader>
            <div className="overflow-x-auto p-4">
              <Sankey
                width={900}
                height={500}
                data={{ nodes: data.nodes, links: data.links }}
                node={<SankeyNodeComponent x={0} y={0} width={0} height={0} index={0} payload={{ name: '', type: '' }} />}
                nodePadding={24}
                nodeWidth={10}
                margin={{ top: 20, right: 160, bottom: 20, left: 20 }}
                link={{ stroke: '#d1d5db', strokeOpacity: 0.5 }}
              >
                <Tooltip
                  formatter={(value) => formatCurrency(Number(value))}
                  contentStyle={{ borderRadius: '8px', border: '1px solid #e5e7eb', fontSize: '13px' }}
                />
              </Sankey>
            </div>
            {/* Legend */}
            <div className="flex flex-wrap items-center justify-center gap-5 border-t border-gray-100 px-4 py-3">
              {[
                { label: 'Income', color: '#22c55e' },
                { label: 'Accounts', color: '#3b82f6' },
                { label: 'Expenses', color: '#ef4444' },
                { label: 'Investments', color: '#8b5cf6' },
                { label: 'Loan Repayments', color: '#f59e0b' },
              ].map((item) => (
                <div key={item.label} className="flex items-center gap-2">
                  <span className="h-3 w-3 rounded-sm" style={{ backgroundColor: item.color }} />
                  <span className="text-xs font-medium text-gray-600">{item.label}</span>
                </div>
              ))}
            </div>
          </Card>

          <div className="mt-6 grid grid-cols-1 gap-4 sm:grid-cols-3">
            <Card>
              <div className="p-5 text-center">
                <p className="text-sm text-gray-500">Total Income</p>
                <p className="mt-1 text-2xl font-bold text-green-600">{formatCurrency(data.summary.total_income)}</p>
              </div>
            </Card>
            <Card>
              <div className="p-5 text-center">
                <p className="text-sm text-gray-500">Total Expenses</p>
                <p className="mt-1 text-2xl font-bold text-red-600">{formatCurrency(data.summary.total_expenses)}</p>
              </div>
            </Card>
            <Card>
              <div className="p-5 text-center">
                <p className="text-sm text-gray-500">Net Savings</p>
                <p className={`mt-1 text-2xl font-bold ${data.summary.net_savings >= 0 ? 'text-green-600' : 'text-red-600'}`}>
                  {formatCurrency(data.summary.net_savings)}
                </p>
              </div>
            </Card>
          </div>
        </>
      )}
    </div>
  )
}
