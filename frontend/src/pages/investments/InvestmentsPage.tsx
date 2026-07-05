import { useState } from 'react'
import { Plus, TrendingUp, TrendingDown, Wallet, X } from 'lucide-react'
import { useNavigate } from 'react-router'
import { Button } from '@/components/ui/Button.tsx'
import { Badge } from '@/components/ui/Badge.tsx'
import { Modal } from '@/components/ui/Modal.tsx'
import { Skeleton } from '@/components/ui/Skeleton.tsx'
import { EmptyState } from '@/components/ui/EmptyState.tsx'
import { KPICard } from '@/components/data/KPICard.tsx'
import { useInvestmentHoldings, useCloseHolding } from '@/hooks/useInvestments.ts'
import { Select } from '@/components/ui/Select.tsx'
import { CloseInstrumentDialog } from '@/components/instruments/CloseInstrumentDialog.tsx'
import { InvestmentForm } from './InvestmentForm.tsx'
import { formatCurrency, formatPercentage } from '@/lib/formatters.ts'
import { INVESTMENT_CLOSURE_REASONS, INVESTMENT_TYPE_LABELS } from '@/types/investment.ts'
import type { InvestmentHolding, InvestmentType } from '@/types/investment.ts'


function HoldingCard({ holding, onClose }: { holding: InvestmentHolding; onClose: (h: InvestmentHolding) => void }) {
  const navigate = useNavigate()
  const principal = parseFloat(holding.principal_amount)
  const current = parseFloat(holding.current_value)
  const returns = current - principal
  const returnPct = principal > 0 ? (returns / principal) * 100 : 0
  const isPositive = returns >= 0

  return (
    <div
      className="relative cursor-pointer rounded-xl border border-gray-200 bg-white p-5 shadow-sm transition-all hover:shadow-md hover:border-gray-300"
      onClick={() => navigate(`/investments/${holding.id}`)}
    >
      <button
        onClick={(e) => { e.stopPropagation(); onClose(holding) }}
        className="absolute top-2 right-2 rounded-full p-1 text-gray-400 hover:bg-red-50 hover:text-red-500 transition-colors"
        title="Close this investment"
      >
        <X className="h-4 w-4" />
      </button>
      <div className="flex items-start justify-between mb-3 pr-6">
        <div>
          <h3 className="font-semibold text-gray-900">{holding.name}</h3>
          <p className="text-xs text-gray-500">{holding.provider || INVESTMENT_TYPE_LABELS[holding.investment_type]}</p>
        </div>
        <Badge variant={isPositive ? 'success' : 'danger'}>
          {isPositive ? '+' : ''}{returnPct.toFixed(1)}%
        </Badge>
      </div>
      <div className="grid grid-cols-2 gap-4 mt-4">
        <div>
          <p className="text-xs text-gray-500">Invested</p>
          <p className="font-medium text-gray-900">{formatCurrency(principal)}</p>
        </div>
        <div>
          <p className="text-xs text-gray-500">Current Value</p>
          <p className={`font-medium ${isPositive ? 'text-green-600' : 'text-red-600'}`}>{formatCurrency(current)}</p>
        </div>
      </div>
      {holding.is_recurring && (
        <p className="mt-3 text-xs text-accent-600">SIP: {formatCurrency(holding.recurring_amount)}/month</p>
      )}
    </div>
  )
}

const investmentTypeOptions = [
  { value: '', label: 'All Types' },
  ...Object.entries(INVESTMENT_TYPE_LABELS).map(([value, label]) => ({ value, label })),
]

export function InvestmentsPage() {
  const [typeFilter, setTypeFilter] = useState('')
  const { data: holdingsData, isLoading } = useInvestmentHoldings({
    page_size: 100,
    is_active: true,
    ...(typeFilter && { investment_type: typeFilter }),
  })
  const [modalOpen, setModalOpen] = useState(false)
  const [closingHolding, setClosingHolding] = useState<InvestmentHolding | null>(null)
  const closeMutation = useCloseHolding()

  const holdings = holdingsData?.results ?? []

  const totalInvested = holdings.reduce((s, h) => s + parseFloat(h.principal_amount), 0)
  const totalCurrent = holdings.reduce((s, h) => s + parseFloat(h.current_value), 0)
  const totalReturns = totalCurrent - totalInvested

  return (
    <div className="page-container">
      <div className="page-header flex items-center justify-between">
        <div>
          <h1 className="page-title">Investments</h1>
          <p className="page-description">{holdings.length} holdings{typeFilter ? ` (${INVESTMENT_TYPE_LABELS[typeFilter as InvestmentType]})` : ''}</p>
        </div>
        <Button onClick={() => setModalOpen(true)}>
          <Plus className="h-4 w-4" />
          Add Holding
        </Button>
      </div>

      {/* Portfolio Summary KPIs */}
      <div className="mb-6 grid grid-cols-1 gap-4 sm:grid-cols-3">
        <KPICard title="Total Invested" value={formatCurrency(totalInvested)} icon={Wallet} iconColor="text-primary-600" iconBg="bg-primary-50" />
        <KPICard title="Current Value" value={formatCurrency(totalCurrent)} icon={TrendingUp} iconColor="text-accent-600" iconBg="bg-accent-50" />
        <KPICard
          title="Total Returns"
          value={formatCurrency(Math.abs(totalReturns))}
          icon={totalReturns >= 0 ? TrendingUp : TrendingDown}
          iconColor={totalReturns >= 0 ? 'text-success-600' : 'text-danger-600'}
          iconBg={totalReturns >= 0 ? 'bg-success-50' : 'bg-danger-50'}
          change={totalInvested > 0 ? { value: formatPercentage((totalReturns / totalInvested) * 100), isPositive: totalReturns >= 0 } : undefined}
        />
      </div>

      <div className="mb-4 max-w-xs">
        <Select
          id="type-filter"
          label="Filter by Type"
          value={typeFilter}
          onChange={(e) => setTypeFilter(e.target.value)}
          options={investmentTypeOptions}
        />
      </div>

      {isLoading ? (
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {Array.from({ length: 6 }).map((_, i) => <Skeleton key={i} className="h-[180px] rounded-xl" />)}
        </div>
      ) : holdings.length === 0 ? (
        <EmptyState
          icon={<TrendingUp className="h-12 w-12" />}
          title="No investments yet"
          description="Track your SIPs, stocks, mutual funds, FDs, and more"
          action={<Button onClick={() => setModalOpen(true)}>Add First Investment</Button>}
        />
      ) : (
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {holdings.map((holding) => (
            <HoldingCard key={holding.id} holding={holding} onClose={setClosingHolding} />
          ))}
        </div>
      )}

      <Modal open={modalOpen} onOpenChange={setModalOpen} title="Add Investment" description="Track a new investment holding">
        <InvestmentForm onSuccess={() => setModalOpen(false)} onCancel={() => setModalOpen(false)} />
      </Modal>

      {closingHolding && (
        <CloseInstrumentDialog
          open={!!closingHolding}
          onOpenChange={(open) => { if (!open) setClosingHolding(null) }}
          instrumentName={closingHolding.name}
          instrumentType="investment"
          closureReasons={INVESTMENT_CLOSURE_REASONS[closingHolding.investment_type] || [{ value: 'other', label: 'Other' }]}
          linkedRules={[]}
          onConfirm={(data) => {
            closeMutation.mutate(
              { id: closingHolding.id, data },
              { onSuccess: () => setClosingHolding(null) },
            )
          }}
          isPending={closeMutation.isPending}
        />
      )}
    </div>
  )
}
