import { useState } from 'react'
import { useParams, useNavigate } from 'react-router'
import { ArrowLeft, TrendingUp, TrendingDown, Wallet, DollarSign, Target } from 'lucide-react'
import { hasFeature } from '@/lib/permissions.ts'
import { Button } from '@/components/ui/Button.tsx'
import { Badge } from '@/components/ui/Badge.tsx'
import { Card, CardHeader, CardTitle } from '@/components/ui/Card.tsx'
import { KPICard } from '@/components/data/KPICard.tsx'
import { Skeleton } from '@/components/ui/Skeleton.tsx'
import { useInvestmentHolding, useHoldingTransactions, useHoldingCalculations, useCloseHolding, useRestructureHolding } from '@/hooks/useInvestments.ts'
import { useRecurringRules } from '@/hooks/useRecurring.ts'
import { GoalSeekSection } from '@/components/instruments/GoalSeekSection.tsx'
import { CloseInstrumentDialog } from '@/components/instruments/CloseInstrumentDialog.tsx'
import { RestructureDialog } from '@/components/instruments/RestructureDialog.tsx'
import { SlideOver } from '@/components/ui/SlideOver.tsx'
import { InvestmentSchedule } from '@/components/instruments/InvestmentSchedule.tsx'
import { formatCurrency, formatDate, formatPercentage } from '@/lib/formatters.ts'
import { INVESTMENT_TYPE_LABELS, INVESTMENT_CLOSURE_REASONS } from '@/types/investment.ts'
import { investmentFieldDefs } from '@/schemas/metadata/fieldDefs.ts'
import type { MetadataSchema } from '@/components/form/MetadataFormFields.tsx'

export function InvestmentDetailPage() {
  const { id } = useParams<{ id: string }>()
  const navigate = useNavigate()
  const { data: holding, isLoading } = useInvestmentHolding(id!)
  const { data: transactions } = useHoldingTransactions(id!)
  const { data: calculations } = useHoldingCalculations(id!)
  const { data: linkedRulesData } = useRecurringRules({ linked_investment: id })
  const [closeOpen, setCloseOpen] = useState(false)
  const [restructureOpen, setRestructureOpen] = useState(false)
  const [goalSeekOpen, setGoalSeekOpen] = useState(false)
  const [scheduleOpen, setScheduleOpen] = useState(false)
  const closeMutation = useCloseHolding()
  const restructureMutation = useRestructureHolding()

  if (isLoading) {
    return (
      <div className="page-container space-y-6">
        <Skeleton className="h-8 w-48" />
        <div className="grid grid-cols-4 gap-4">
          {Array.from({ length: 4 }).map((_, i) => (
            <Skeleton key={i} className="h-24" />
          ))}
        </div>
        <Skeleton className="h-64" />
      </div>
    )
  }

  if (!holding) {
    return (
      <div className="page-container">
        <p className="text-gray-500">Investment not found.</p>
        <Button variant="outline" onClick={() => navigate('/investments')} className="mt-4">
          Back to Investments
        </Button>
      </div>
    )
  }

  const principal = parseFloat(holding.principal_amount)
  const current = parseFloat(holding.current_value)
  const returns = current - principal
  const returnPct = principal > 0 ? (returns / principal) * 100 : 0
  const isPositive = returns >= 0
  const txnList = transactions ?? []
  const linkedRules = linkedRulesData?.results ?? []
  const fieldDefs: MetadataSchema = investmentFieldDefs[holding.investment_type] ?? {}

  return (
    <div className="page-container">
      {/* Header */}
      <div className="mb-6">
        <button
          onClick={() => navigate('/investments')}
          className="mb-3 flex items-center gap-1 text-sm text-gray-500 hover:text-gray-700"
        >
          <ArrowLeft className="h-4 w-4" /> Back to Investments
        </button>
        <div className="flex items-start justify-between">
          <div>
            <h1 className="text-2xl font-bold text-gray-900">{holding.name}</h1>
            <div className="mt-1 flex items-center gap-2">
              <Badge variant="info">
                {INVESTMENT_TYPE_LABELS[holding.investment_type] || holding.investment_type}
              </Badge>
              <Badge variant={holding.is_active ? 'success' : 'default'}>
                {holding.is_active ? 'Active' : 'Closed'}
              </Badge>
              {holding.provider && <span className="text-sm text-gray-500">{holding.provider}</span>}
            </div>
            {holding.closure_reason && (
              <p className="mt-1 text-sm text-gray-500">
                Closed: {holding.closure_reason.replace(/_/g, ' ')}{' '}
                {holding.closed_at && `on ${formatDate(holding.closed_at)}`}
              </p>
            )}
          </div>
          {holding.is_active && (
            <div className="flex gap-2">
              {hasFeature('simulation') && (
                <Button variant="outline" onClick={() => setScheduleOpen(true)}>
                  Schedule
                </Button>
              )}
              {hasFeature('goal_seek') && (
                <Button variant="outline" onClick={() => setGoalSeekOpen(true)}>
                  <Target className="h-4 w-4 mr-1" /> Goal Seek
                </Button>
              )}
              <Button variant="outline" onClick={() => setRestructureOpen(true)}>
                Restructure
              </Button>
              <Button variant="danger" onClick={() => setCloseOpen(true)}>
                Close
              </Button>
            </div>
          )}
        </div>
      </div>

      {/* KPI Cards */}
      <div className="mb-6 grid grid-cols-2 gap-4 sm:grid-cols-4">
        <KPICard title="Invested" value={formatCurrency(principal)} icon={Wallet} iconColor="text-primary-600" iconBg="bg-primary-50" />
        <KPICard title="Current Value" value={formatCurrency(current)} icon={TrendingUp} iconColor="text-accent-600" iconBg="bg-accent-50" />
        <KPICard
          title="Returns"
          value={formatCurrency(Math.abs(returns))}
          icon={isPositive ? TrendingUp : TrendingDown}
          iconColor={isPositive ? 'text-success-600' : 'text-danger-600'}
          iconBg={isPositive ? 'bg-success-50' : 'bg-danger-50'}
        />
        <KPICard title="Return %" value={formatPercentage(returnPct)} icon={DollarSign} iconColor="text-gray-600" iconBg="bg-gray-50" />
      </div>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
        <div className="lg:col-span-2 space-y-6">
          {/* Metadata */}
          {Object.keys(fieldDefs).length > 0 && holding.metadata && Object.keys(holding.metadata).length > 0 && (
            <Card>
              <CardHeader>
                <CardTitle>Details</CardTitle>
              </CardHeader>
              <div className="grid grid-cols-2 gap-x-6 gap-y-3">
                {Object.entries(fieldDefs).map(([key, def]) => {
                  const val = holding.metadata[key]
                  if (val === undefined || val === null || val === '') return null
                  return (
                    <div key={key}>
                      <p className="text-xs text-gray-500">{def.label}</p>
                      <p className="text-sm font-medium text-gray-900">
                        {typeof val === 'boolean' ? (val ? 'Yes' : 'No') : String(val)}
                      </p>
                    </div>
                  )
                })}
              </div>
            </Card>
          )}

          {/* Transactions */}
          <Card>
            <CardHeader>
              <CardTitle>Transactions</CardTitle>
            </CardHeader>
            {txnList.length === 0 ? (
              <p className="text-sm text-gray-500">No transactions recorded yet.</p>
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full text-sm">
                  <thead>
                    <tr className="border-b text-left text-xs text-gray-500">
                      <th className="pb-2">Date</th>
                      <th className="pb-2">Action</th>
                      <th className="pb-2 text-right">Amount</th>
                      <th className="pb-2 text-right">Units</th>
                      <th className="pb-2 text-right">Price/Unit</th>
                      <th className="pb-2">Notes</th>
                    </tr>
                  </thead>
                  <tbody>
                    {txnList.map((txn: any) => (
                      <tr key={txn.id} className="border-b last:border-0">
                        <td className="py-2">{formatDate(txn.date)}</td>
                        <td className="py-2">
                          <Badge variant={txn.action === 'buy' ? 'success' : txn.action === 'sell' ? 'danger' : 'info'}>
                            {txn.action}
                          </Badge>
                        </td>
                        <td className="py-2 text-right">{formatCurrency(parseFloat(txn.amount))}</td>
                        <td className="py-2 text-right">{txn.units || '\u2014'}</td>
                        <td className="py-2 text-right">
                          {txn.price_per_unit ? formatCurrency(parseFloat(txn.price_per_unit)) : '\u2014'}
                        </td>
                        <td className="py-2 text-gray-500">{txn.notes || '\u2014'}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </Card>
        </div>

        {/* Right sidebar */}
        <div className="space-y-6">
          {/* Calculations */}
          {calculations && Object.keys(calculations).length > 0 && (
            <Card>
              <CardHeader>
                <CardTitle>Calculations</CardTitle>
              </CardHeader>
              <div className="space-y-3">
                {Object.entries(calculations).map(([key, val]) => {
                  if (val === null || val === undefined) return null
                  const label = key
                    .replace(/_/g, ' ')
                    .replace(/\b\w/g, (c) => c.toUpperCase())
                  const displayVal =
                    typeof val === 'number'
                      ? key.includes('rate') || key.includes('pct') || key.includes('percent')
                        ? formatPercentage(val)
                        : formatCurrency(val)
                      : String(val)
                  return (
                    <div key={key}>
                      <p className="text-xs text-gray-500">{label}</p>
                      <p className="text-sm font-medium text-gray-900">{displayVal}</p>
                    </div>
                  )
                })}
              </div>
            </Card>
          )}

          {/* Linked Recurring Rules */}
          {linkedRules.length > 0 && (
            <Card>
              <CardHeader>
                <CardTitle>Linked Recurring Rules</CardTitle>
              </CardHeader>
              <div className="space-y-2">
                {linkedRules.map((rule: any) => (
                  <div key={rule.id} className="flex items-center justify-between rounded-lg border border-gray-200 p-3">
                    <div>
                      <p className="text-sm font-medium text-gray-900">{rule.name}</p>
                      <p className="text-xs text-gray-500">
                        {rule.frequency} · {formatCurrency(parseFloat(rule.amount))}
                      </p>
                    </div>
                    <Badge
                      variant={
                        rule.status === 'active' ? 'success' : rule.status === 'paused' ? 'warning' : 'default'
                      }
                    >
                      {rule.status}
                    </Badge>
                  </div>
                ))}
              </div>
            </Card>
          )}

          {/* Info */}
          <Card>
            <CardHeader>
              <CardTitle>Info</CardTitle>
            </CardHeader>
            <div className="space-y-2 text-sm">
              {holding.start_date && (
                <div>
                  <span className="text-gray-500">Start Date:</span>{' '}
                  <span className="font-medium">{formatDate(holding.start_date)}</span>
                </div>
              )}
              {holding.end_date && (
                <div>
                  <span className="text-gray-500">End Date:</span>{' '}
                  <span className="font-medium">{formatDate(holding.end_date)}</span>
                </div>
              )}
              {holding.expected_return_rate && (
                <div>
                  <span className="text-gray-500">Expected Return:</span>{' '}
                  <span className="font-medium">{holding.expected_return_rate}%</span>
                </div>
              )}
              <div>
                <span className="text-gray-500">Created:</span>{' '}
                <span className="font-medium">{formatDate(holding.created_at)}</span>
              </div>
            </div>
          </Card>
        </div>
      </div>

      {/* Restructure dialog */}
      {restructureOpen && (
        <RestructureDialog
          open={restructureOpen}
          onOpenChange={setRestructureOpen}
          instrumentType="investment"
          instrumentName={holding.name}
          currentValues={{
            recurring_amount: holding.recurring_amount,
            expected_return_rate: holding.expected_return_rate,
            end_date: holding.end_date,
          }}
          hasLinkedRules={linkedRules.some((r: any) => r.status === 'active')}
          onConfirm={(data) => {
            restructureMutation.mutate({ id: holding.id, data }, { onSuccess: () => setRestructureOpen(false) })
          }}
          isPending={restructureMutation.isPending}
        />
      )}

      {/* Close dialog */}
      {closeOpen && (
        <CloseInstrumentDialog
          open={closeOpen}
          onOpenChange={setCloseOpen}
          instrumentName={holding.name}
          instrumentType="investment"
          closureReasons={INVESTMENT_CLOSURE_REASONS[holding.investment_type] || [{ value: 'other', label: 'Other' }]}
          linkedRules={linkedRules
            .filter((r: any) => r.status === 'active')
            .map((r: any) => ({
              id: r.id,
              name: r.name,
              amount: formatCurrency(parseFloat(r.amount)),
              frequency: r.frequency,
            }))}
          onConfirm={(data) => {
            closeMutation.mutate(
              { id: holding.id, data },
              {
                onSuccess: () => {
                  setCloseOpen(false)
                  navigate('/investments')
                },
              },
            )
          }}
          isPending={closeMutation.isPending}
        />
      )}

      {/* Goal Seek SlideOver */}
      {holding.is_active && (
        <SlideOver open={goalSeekOpen} onOpenChange={setGoalSeekOpen} title="Goal Seek Calculator" description={holding.name}>
          <GoalSeekSection
            instrumentType="investment"
            instrumentSubType={holding.investment_type}
            instrumentId={holding.id}
            instrumentName={holding.name}
            bare
          />
        </SlideOver>
      )}

      {/* Investment Schedule SlideOver */}
      {holding.is_active && (
        <InvestmentSchedule
          open={scheduleOpen}
          onOpenChange={setScheduleOpen}
          holdingId={holding.id}
          holdingName={holding.name}
          investmentType={holding.investment_type}
        />
      )}
    </div>
  )
}
