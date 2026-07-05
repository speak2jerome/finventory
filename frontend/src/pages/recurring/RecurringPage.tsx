import { useState } from 'react'
import { Plus, RefreshCw, Play, Pause, XCircle } from 'lucide-react'
import { Button } from '@/components/ui/Button.tsx'
import { Badge } from '@/components/ui/Badge.tsx'
import { StatusBadge } from '@/components/ui/StatusBadge.tsx'
import { Modal } from '@/components/ui/Modal.tsx'
import { Skeleton } from '@/components/ui/Skeleton.tsx'
import { EmptyState } from '@/components/ui/EmptyState.tsx'
import { CurrencyDisplay } from '@/components/data/CurrencyDisplay.tsx'
import { Input } from '@/components/ui/Input.tsx'
import { useRecurringRules, usePauseRule, useResumeRule, useCancelRule, useGenerateRecurring } from '@/hooks/useRecurring.ts'
import { RecurringForm } from './RecurringForm.tsx'
import { TaxIntegrationPrompt } from './TaxIntegrationPrompt.tsx'
import { TaxCalculatorDialog } from './TaxCalculatorDialog.tsx'
import { formatDate } from '@/lib/formatters.ts'
import type { RecurringRule } from '@/types/recurring.ts'
import { INCOME_CATEGORIES } from '@/types/recurring.ts'

function addMonths(date: Date, months: number): string {
  const d = new Date(date)
  d.setMonth(d.getMonth() + months)
  return d.toISOString().split('T')[0]
}

function RuleCard({
  rule,
  onPause,
  onResume,
  onCancel,
}: {
  rule: RecurringRule
  onPause: (rule: RecurringRule) => void
  onResume: (rule: RecurringRule) => void
  onCancel: (rule: RecurringRule) => void
}) {
  const isIncome = rule.transaction_type === 'income'

  return (
    <div className="flex items-center justify-between rounded-lg border border-gray-200 bg-white p-4 transition-colors hover:bg-gray-50">
      <div className="flex items-center gap-4">
        <div className={`flex h-10 w-10 items-center justify-center rounded-lg ${isIncome ? 'bg-green-50 text-green-600' : 'bg-red-50 text-red-600'}`}>
          <RefreshCw className="h-5 w-5" />
        </div>
        <div>
          <div className="flex items-center gap-2">
            <h3 className="font-medium text-gray-900">{rule.name}</h3>
            <StatusBadge status={rule.status} />
            {rule.metadata?.tax_calculated === true && <Badge variant="info">Tax Plan</Badge>}
            {rule.recurring_category === 'tax_payment' && rule.linked_rule_name && (
              <Badge variant="warning">Tax for {rule.linked_rule_name}</Badge>
            )}
          </div>
          <p className="text-xs text-gray-500">
            {rule.frequency} &middot; {rule.account_name}
            {rule.next_occurrence && <> &middot; Next: {formatDate(rule.next_occurrence)}</>}
            {rule.linked_investment_name && <> &middot; Linked: {rule.linked_investment_name}</>}
            {rule.linked_liability_name && <> &middot; Linked: {rule.linked_liability_name}</>}
            {rule.end_date && <> &middot; Until: {formatDate(rule.end_date)}</>}
            {rule.paused_until && <> &middot; Paused until: {formatDate(rule.paused_until)}</>}
          </p>
        </div>
      </div>
      <div className="flex items-center gap-3">
        <CurrencyDisplay amount={rule.amount} size="sm" />
        <Badge variant={isIncome ? 'success' : 'danger'}>{rule.transaction_type}</Badge>
        {rule.status === 'active' && (
          <>
            <Button variant="ghost" size="sm" onClick={() => onPause(rule)}>
              <Pause className="h-4 w-4" />
            </Button>
            <Button variant="ghost" size="sm" className="text-red-500 hover:text-red-700" onClick={() => onCancel(rule)}>
              <XCircle className="h-4 w-4" />
            </Button>
          </>
        )}
        {rule.status === 'paused' && (
          <>
            <Button variant="ghost" size="sm" onClick={() => onResume(rule)}>
              <Play className="h-4 w-4" />
            </Button>
            <Button variant="ghost" size="sm" className="text-red-500 hover:text-red-700" onClick={() => onCancel(rule)}>
              <XCircle className="h-4 w-4" />
            </Button>
          </>
        )}
      </div>
    </div>
  )
}

type PauseDuration = '1' | '2' | '3' | '6' | 'custom' | 'indefinite'

function PauseDialog({
  rule,
  open,
  onOpenChange,
}: {
  rule: RecurringRule | null
  open: boolean
  onOpenChange: (open: boolean) => void
}) {
  const pauseMutation = usePauseRule()
  const [duration, setDuration] = useState<PauseDuration>('1')
  const [customDate, setCustomDate] = useState('')

  const options: { value: PauseDuration; label: string }[] = [
    { value: '1', label: '1 month' },
    { value: '2', label: '2 months' },
    { value: '3', label: '3 months' },
    { value: '6', label: '6 months' },
    { value: 'custom', label: 'Custom date' },
    { value: 'indefinite', label: 'Indefinitely' },
  ]

  function handleConfirm() {
    if (!rule) return

    let paused_until: string | undefined
    if (duration === 'indefinite') {
      paused_until = undefined
    } else if (duration === 'custom') {
      paused_until = customDate || undefined
    } else {
      paused_until = addMonths(new Date(), parseInt(duration))
    }

    pauseMutation.mutate(
      { id: rule.id, paused_until },
      {
        onSuccess: () => {
          onOpenChange(false)
          setDuration('1')
          setCustomDate('')
        },
      }
    )
  }

  return (
    <Modal open={open} onOpenChange={onOpenChange} title="Pause Rule" description={rule ? `Pause "${rule.name}"` : ''}>
      <div className="space-y-3">
        {options.map((opt) => (
          <label
            key={opt.value}
            className={`flex cursor-pointer items-center gap-3 rounded-lg border p-3 transition-colors ${
              duration === opt.value ? 'border-blue-500 bg-blue-50' : 'border-gray-200 hover:bg-gray-50'
            }`}
          >
            <input
              type="radio"
              name="pause-duration"
              value={opt.value}
              checked={duration === opt.value}
              onChange={() => setDuration(opt.value)}
              className="h-4 w-4 text-blue-600"
            />
            <span className="text-sm font-medium text-gray-900">{opt.label}</span>
          </label>
        ))}

        {duration === 'custom' && (
          <div className="pl-7">
            <Input
              type="date"
              value={customDate}
              onChange={(e) => setCustomDate(e.target.value)}
              min={new Date().toISOString().split('T')[0]}
            />
          </div>
        )}
      </div>

      <div className="mt-6 flex justify-end gap-2">
        <Button variant="outline" onClick={() => onOpenChange(false)}>
          Cancel
        </Button>
        <Button
          onClick={handleConfirm}
          loading={pauseMutation.isPending}
          disabled={duration === 'custom' && !customDate}
        >
          Pause Rule
        </Button>
      </div>
    </Modal>
  )
}

function ResumeDialog({
  rule,
  open,
  onOpenChange,
}: {
  rule: RecurringRule | null
  open: boolean
  onOpenChange: (open: boolean) => void
}) {
  const resumeMutation = useResumeRule()
  const [includeCurrentMonth, setIncludeCurrentMonth] = useState(true)

  const today = new Date()
  const ruleDay = rule ? parseInt(rule.start_date.split('-')[2], 10) : 0
  const dayHasPassed = ruleDay < today.getDate()

  function handleConfirm() {
    if (!rule) return
    resumeMutation.mutate(
      { id: rule.id, include_current_month: includeCurrentMonth },
      {
        onSuccess: () => {
          onOpenChange(false)
          setIncludeCurrentMonth(true)
        },
      }
    )
  }

  return (
    <Modal open={open} onOpenChange={onOpenChange} title="Resume Rule" description={rule ? `Resume "${rule.name}"` : ''}>
      {dayHasPassed && (
        <p className="mb-4 text-sm text-amber-600">
          The payment date (day {ruleDay}) has already passed this month.
        </p>
      )}

      <div className="space-y-3">
        <label
          className={`flex cursor-pointer items-center gap-3 rounded-lg border p-3 transition-colors ${
            includeCurrentMonth ? 'border-blue-500 bg-blue-50' : 'border-gray-200 hover:bg-gray-50'
          }`}
        >
          <input
            type="radio"
            name="resume-option"
            checked={includeCurrentMonth}
            onChange={() => setIncludeCurrentMonth(true)}
            className="h-4 w-4 text-blue-600"
          />
          <span className="text-sm font-medium text-gray-900">Add this month's entry</span>
        </label>
        <label
          className={`flex cursor-pointer items-center gap-3 rounded-lg border p-3 transition-colors ${
            !includeCurrentMonth ? 'border-blue-500 bg-blue-50' : 'border-gray-200 hover:bg-gray-50'
          }`}
        >
          <input
            type="radio"
            name="resume-option"
            checked={!includeCurrentMonth}
            onChange={() => setIncludeCurrentMonth(false)}
            className="h-4 w-4 text-blue-600"
          />
          <span className="text-sm font-medium text-gray-900">Resume from next month</span>
        </label>
      </div>

      <div className="mt-6 flex justify-end gap-2">
        <Button variant="outline" onClick={() => onOpenChange(false)}>
          Cancel
        </Button>
        <Button onClick={handleConfirm} loading={resumeMutation.isPending}>
          Resume Rule
        </Button>
      </div>
    </Modal>
  )
}

function CancelConfirmDialog({
  rule,
  open,
  onOpenChange,
}: {
  rule: RecurringRule | null
  open: boolean
  onOpenChange: (open: boolean) => void
}) {
  const cancelMutation = useCancelRule()

  function handleConfirm() {
    if (!rule) return
    cancelMutation.mutate(rule.id, {
      onSuccess: () => onOpenChange(false),
    })
  }

  return (
    <Modal open={open} onOpenChange={onOpenChange} title="End Rule" description="This action cannot be undone.">
      <p className="text-sm text-gray-600">
        Are you sure you want to end <strong>{rule?.name}</strong>? All pending instances will be skipped.
      </p>

      <div className="mt-6 flex justify-end gap-2">
        <Button variant="outline" onClick={() => onOpenChange(false)}>
          Cancel
        </Button>
        <Button variant="danger" onClick={handleConfirm} loading={cancelMutation.isPending}>
          End Rule
        </Button>
      </div>
    </Modal>
  )
}

export function RecurringPage() {
  const { data, isLoading } = useRecurringRules({ page_size: 100 })
  const generateMutation = useGenerateRecurring()
  const [modalOpen, setModalOpen] = useState(false)

  const [pausingRule, setPausingRule] = useState<RecurringRule | null>(null)
  const [resumingRule, setResumingRule] = useState<RecurringRule | null>(null)
  const [cancellingRule, setCancellingRule] = useState<RecurringRule | null>(null)
  const [newlyCreatedRule, setNewlyCreatedRule] = useState<RecurringRule | null>(null)
  const [showTaxPrompt, setShowTaxPrompt] = useState(false)
  const [showTaxCalculator, setShowTaxCalculator] = useState(false)

  const handleFormSuccess = (rule?: RecurringRule) => {
    setModalOpen(false)
    if (rule && rule.transaction_type === 'income' && INCOME_CATEGORIES.includes(rule.recurring_category as typeof INCOME_CATEGORIES[number])) {
      setNewlyCreatedRule(rule)
      setShowTaxPrompt(true)
    }
  }

  const rules = data?.results ?? []

  return (
    <div className="page-container">
      <div className="page-header flex items-center justify-between">
        <div>
          <h1 className="page-title">Recurring Templates</h1>
          <p className="page-description">Manage your recurring income and expenses</p>
        </div>
        <div className="flex gap-2">
          <Button variant="outline" onClick={() => generateMutation.mutate(7)} loading={generateMutation.isPending}>
            <RefreshCw className="h-4 w-4" />
            Generate
          </Button>
          <Button onClick={() => setModalOpen(true)}>
            <Plus className="h-4 w-4" />
            Add Rule
          </Button>
        </div>
      </div>

      {isLoading ? (
        <div className="space-y-3">
          {Array.from({ length: 5 }).map((_, i) => <Skeleton key={i} className="h-[72px] rounded-lg" />)}
        </div>
      ) : rules.length === 0 ? (
        <EmptyState
          icon={<RefreshCw className="h-12 w-12" />}
          title="No recurring templates"
          description="Create templates for your salary, rent, SIP, and other recurring transactions"
          action={<Button onClick={() => setModalOpen(true)}>Create First Template</Button>}
        />
      ) : (
        <div className="space-y-2">
          {rules.map((rule) => (
            <RuleCard
              key={rule.id}
              rule={rule}
              onPause={setPausingRule}
              onResume={setResumingRule}
              onCancel={setCancellingRule}
            />
          ))}
        </div>
      )}

      <Modal open={modalOpen} onOpenChange={setModalOpen} title="New Recurring Rule" description="Create a template for recurring transactions">
        <RecurringForm onSuccess={handleFormSuccess} onCancel={() => setModalOpen(false)} />
      </Modal>

      <PauseDialog
        rule={pausingRule}
        open={!!pausingRule}
        onOpenChange={(open) => { if (!open) setPausingRule(null) }}
      />

      <ResumeDialog
        rule={resumingRule}
        open={!!resumingRule}
        onOpenChange={(open) => { if (!open) setResumingRule(null) }}
      />

      <CancelConfirmDialog
        rule={cancellingRule}
        open={!!cancellingRule}
        onOpenChange={(open) => { if (!open) setCancellingRule(null) }}
      />

      {newlyCreatedRule && (
        <>
          <TaxIntegrationPrompt
            open={showTaxPrompt}
            onOpenChange={setShowTaxPrompt}
            rule={newlyCreatedRule}
            onCalculateTax={() => { setShowTaxPrompt(false); setShowTaxCalculator(true); }}
            onSkip={() => { setShowTaxPrompt(false); setNewlyCreatedRule(null); }}
          />
          <TaxCalculatorDialog
            open={showTaxCalculator}
            onOpenChange={setShowTaxCalculator}
            rule={newlyCreatedRule}
            onComplete={() => { setShowTaxCalculator(false); setNewlyCreatedRule(null); }}
          />
        </>
      )}
    </div>
  )
}
