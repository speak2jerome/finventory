import { Archive } from 'lucide-react'
import { Badge } from '@/components/ui/Badge.tsx'
import { EmptyState } from '@/components/ui/EmptyState.tsx'
import { Tabs, TabsList, TabsTrigger, TabsContent } from '@/components/ui/Tabs.tsx'
import { useInvestmentHoldings } from '@/hooks/useInvestments.ts'
import { useLiabilities } from '@/hooks/useLiabilities.ts'
import { INVESTMENT_TYPE_LABELS } from '@/types/investment.ts'
import { LIABILITY_TYPE_LABELS } from '@/types/liability.ts'
import { formatCurrency } from '@/lib/formatters.ts'
import type { InvestmentHolding } from '@/types/investment.ts'
import type { Liability } from '@/types/liability.ts'

function ClosedInvestmentCard({ holding }: { holding: InvestmentHolding }) {
  return (
    <div className="rounded-xl border border-gray-200 bg-white p-5 shadow-sm">
      <div className="flex items-start justify-between mb-2">
        <div>
          <h3 className="font-semibold text-gray-900">{holding.name}</h3>
          <p className="text-xs text-gray-500">{INVESTMENT_TYPE_LABELS[holding.investment_type] || holding.investment_type}</p>
        </div>
        {holding.closure_reason && (
          <Badge variant="default">{holding.closure_reason.replace(/_/g, ' ').replace(/\b\w/g, c => c.toUpperCase())}</Badge>
        )}
      </div>
      <div className="grid grid-cols-2 gap-4 mt-3">
        <div>
          <p className="text-xs text-gray-500">Final Value</p>
          <p className="font-medium text-gray-900">{formatCurrency(parseFloat(holding.current_value))}</p>
        </div>
        <div>
          <p className="text-xs text-gray-500">Closed</p>
          <p className="font-medium text-gray-700">{holding.closed_at ? new Date(holding.closed_at).toLocaleDateString('en-IN', { day: 'numeric', month: 'short', year: 'numeric' }) : '—'}</p>
        </div>
      </div>
      {holding.closure_notes && (
        <p className="mt-2 text-xs text-gray-500 italic">{holding.closure_notes}</p>
      )}
    </div>
  )
}

function ClosedLiabilityCard({ liability }: { liability: Liability }) {
  return (
    <div className="rounded-xl border border-gray-200 bg-white p-5 shadow-sm">
      <div className="flex items-start justify-between mb-2">
        <div>
          <h3 className="font-semibold text-gray-900">{liability.name}</h3>
          <p className="text-xs text-gray-500">{LIABILITY_TYPE_LABELS[liability.liability_type] || liability.liability_type}{liability.lender_name ? ` · ${liability.lender_name}` : ''}</p>
        </div>
        {liability.closure_reason && (
          <Badge variant="default">{liability.closure_reason.replace(/_/g, ' ').replace(/\b\w/g, c => c.toUpperCase())}</Badge>
        )}
      </div>
      <div className="grid grid-cols-2 gap-4 mt-3">
        <div>
          <p className="text-xs text-gray-500">Original Amount</p>
          <p className="font-medium text-gray-900">{formatCurrency(parseFloat(liability.original_amount))}</p>
        </div>
        <div>
          <p className="text-xs text-gray-500">Closed</p>
          <p className="font-medium text-gray-700">{liability.closed_at ? new Date(liability.closed_at).toLocaleDateString('en-IN', { day: 'numeric', month: 'short', year: 'numeric' }) : '—'}</p>
        </div>
      </div>
      {liability.closure_notes && (
        <p className="mt-2 text-xs text-gray-500 italic">{liability.closure_notes}</p>
      )}
    </div>
  )
}

export function ArchivePage() {
  const { data: investmentsData, isLoading: investmentsLoading } = useInvestmentHoldings({ is_active: false, page_size: 100 })
  const { data: liabilitiesData, isLoading: liabilitiesLoading } = useLiabilities({ is_active: false, page_size: 100 })

  const closedInvestments = investmentsData?.results ?? []
  const closedLiabilities = liabilitiesData?.results ?? []

  return (
    <div className="page-container">
      <div className="page-header">
        <h1 className="page-title">Archive</h1>
        <p className="page-description">Past investments and closed liabilities</p>
      </div>

      <Tabs defaultValue="investments">
        <TabsList>
          <TabsTrigger value="investments">Past Investments ({closedInvestments.length})</TabsTrigger>
          <TabsTrigger value="liabilities">Closed Liabilities ({closedLiabilities.length})</TabsTrigger>
        </TabsList>
        <TabsContent value="investments">
          {investmentsLoading ? (
            <p className="text-sm text-gray-500">Loading...</p>
          ) : closedInvestments.length === 0 ? (
            <EmptyState
              icon={<Archive className="h-12 w-12" />}
              title="No closed investments"
              description="Investments you close will appear here"
            />
          ) : (
            <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
              {closedInvestments.map((h) => <ClosedInvestmentCard key={h.id} holding={h} />)}
            </div>
          )}
        </TabsContent>
        <TabsContent value="liabilities">
          {liabilitiesLoading ? (
            <p className="text-sm text-gray-500">Loading...</p>
          ) : closedLiabilities.length === 0 ? (
            <EmptyState
              icon={<Archive className="h-12 w-12" />}
              title="No closed liabilities"
              description="Liabilities you close will appear here"
            />
          ) : (
            <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
              {closedLiabilities.map((l) => <ClosedLiabilityCard key={l.id} liability={l} />)}
            </div>
          )}
        </TabsContent>
      </Tabs>
    </div>
  )
}
