import { useState } from 'react'
import { Plus, CreditCard, TrendingDown, Calendar, X } from 'lucide-react'
import { useNavigate } from 'react-router'
import { Button } from '@/components/ui/Button.tsx'
import { Badge } from '@/components/ui/Badge.tsx'
import { Modal } from '@/components/ui/Modal.tsx'
import { Skeleton } from '@/components/ui/Skeleton.tsx'
import { EmptyState } from '@/components/ui/EmptyState.tsx'
import { ProgressBar } from '@/components/ui/ProgressBar.tsx'
import { KPICard } from '@/components/data/KPICard.tsx'
import { useLiabilities, useDebtSummary, useCloseLiability } from '@/hooks/useLiabilities.ts'
import { Select } from '@/components/ui/Select.tsx'
import { CloseInstrumentDialog } from '@/components/instruments/CloseInstrumentDialog.tsx'
import { LiabilityForm } from './LiabilityForm.tsx'
import { formatCurrency, formatDate } from '@/lib/formatters.ts'
import { LIABILITY_CLOSURE_REASONS, LIABILITY_TYPE_LABELS } from '@/types/liability.ts'
import type { Liability } from '@/types/liability.ts'

const typeLabels: Record<string, string> = {
  home_loan: 'Home Loan',
  car_loan: 'Car Loan',
  personal_loan: 'Personal Loan',
  education_loan: 'Education Loan',
  credit_card_debt: 'Credit Card',
  business_loan: 'Business Loan',
  gold_loan: 'Gold Loan',
  mortgage: 'Mortgage',
  medical_loan: 'Medical Loan',
  other: 'Other',
}

function LiabilityCard({ liability, onClose }: { liability: Liability; onClose: (l: Liability) => void }) {
  const navigate = useNavigate()
  const original = parseFloat(liability.original_amount)
  const current = parseFloat(liability.current_balance)
  const paidOff = original - current
  const progress = original > 0 ? (paidOff / original) * 100 : 0

  return (
    <div
      className="relative cursor-pointer rounded-xl border border-gray-200 bg-white p-5 shadow-sm transition-all hover:shadow-md hover:border-gray-300"
      onClick={() => navigate(`/liabilities/${liability.id}`)}
    >
      <button
        onClick={(e) => { e.stopPropagation(); onClose(liability) }}
        className="absolute top-2 right-2 rounded-full p-1 text-gray-400 hover:bg-red-50 hover:text-red-500 transition-colors"
        title="Close this liability"
      >
        <X className="h-4 w-4" />
      </button>
      <div className="flex items-start justify-between mb-3 pr-6">
        <div>
          <h3 className="font-semibold text-gray-900">{liability.name}</h3>
          <p className="text-xs text-gray-500">{typeLabels[liability.liability_type] || liability.liability_type} {liability.lender_name && `· ${liability.lender_name}`}</p>
        </div>
        <Badge variant="success">Active</Badge>
      </div>

      <div className="grid grid-cols-2 gap-4 mb-3">
        <div>
          <p className="text-xs text-gray-500">Outstanding</p>
          <p className="font-semibold text-red-600">{formatCurrency(current)}</p>
        </div>
        <div>
          <p className="text-xs text-gray-500">EMI</p>
          <p className="font-medium text-gray-900">{formatCurrency(liability.emi_amount)}/mo</p>
        </div>
      </div>

      <ProgressBar value={progress} color={progress > 75 ? 'success' : progress > 50 ? 'accent' : 'warning'} showLabel />

      <div className="mt-2 flex items-center justify-between text-xs text-gray-500">
        <span>{parseFloat(liability.interest_rate)}% p.a.</span>
        {liability.end_date && <span>Ends {formatDate(liability.end_date)}</span>}
      </div>
    </div>
  )
}

const liabilityTypeOptions = [
  { value: '', label: 'All Types' },
  ...Object.entries(LIABILITY_TYPE_LABELS).map(([value, label]) => ({ value, label })),
]

export function LiabilitiesPage() {
  const [typeFilter, setTypeFilter] = useState('')
  const { data, isLoading } = useLiabilities({
    page_size: 100,
    is_active: true,
    ...(typeFilter && { liability_type: typeFilter }),
  })
  const { data: debtSummary } = useDebtSummary()
  const [modalOpen, setModalOpen] = useState(false)
  const [closingLiability, setClosingLiability] = useState<Liability | null>(null)
  const closeMutation = useCloseLiability()

  const liabilities = data?.results ?? []

  return (
    <div className="page-container">
      <div className="page-header flex items-center justify-between">
        <div>
          <h1 className="page-title">Liabilities</h1>
          <p className="page-description">Track your loans, EMIs, and debt repayment</p>
        </div>
        <Button onClick={() => setModalOpen(true)}>
          <Plus className="h-4 w-4" />
          Add Liability
        </Button>
      </div>

      <div className="mb-6 grid grid-cols-1 gap-4 sm:grid-cols-3">
        <KPICard title="Total Outstanding" value={formatCurrency(debtSummary?.total_outstanding ?? 0)} icon={CreditCard} iconColor="text-danger-600" iconBg="bg-danger-50" />
        <KPICard title="Monthly EMI" value={formatCurrency(debtSummary?.total_emi ?? 0)} icon={Calendar} iconColor="text-warning-600" iconBg="bg-warning-50" />
        <KPICard title="Active Loans" value={String(debtSummary?.liabilities_count ?? 0)} icon={TrendingDown} iconColor="text-primary-600" iconBg="bg-primary-50" />
      </div>

      <div className="mb-4 max-w-xs">
        <Select
          id="type-filter"
          label="Filter by Type"
          value={typeFilter}
          onChange={(e) => setTypeFilter(e.target.value)}
          options={liabilityTypeOptions}
        />
      </div>

      {isLoading ? (
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {Array.from({ length: 4 }).map((_, i) => <Skeleton key={i} className="h-[220px] rounded-xl" />)}
        </div>
      ) : liabilities.length === 0 ? (
        <EmptyState icon={<CreditCard className="h-12 w-12" />} title="No liabilities" description="Add your loans and debts to track repayment progress" action={<Button onClick={() => setModalOpen(true)}>Add First Liability</Button>} />
      ) : (
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {liabilities.map((l) => <LiabilityCard key={l.id} liability={l} onClose={setClosingLiability} />)}
        </div>
      )}

      <Modal open={modalOpen} onOpenChange={setModalOpen} title="Add Liability" description="Track a new loan or debt">
        <LiabilityForm onSuccess={() => setModalOpen(false)} onCancel={() => setModalOpen(false)} />
      </Modal>

      {closingLiability && (
        <CloseInstrumentDialog
          open={!!closingLiability}
          onOpenChange={(open) => { if (!open) setClosingLiability(null) }}
          instrumentName={closingLiability.name}
          instrumentType="liability"
          instrumentId={closingLiability.id}
          closureReasons={LIABILITY_CLOSURE_REASONS[closingLiability.liability_type] || [{ value: 'other', label: 'Other' }]}
          linkedRules={[]}
          onConfirm={(data) => {
            closeMutation.mutate(
              { id: closingLiability.id, data },
              { onSuccess: () => setClosingLiability(null) },
            )
          }}
          isPending={closeMutation.isPending}
        />
      )}
    </div>
  )
}
