import { useState } from 'react'
import { useParams, useNavigate } from 'react-router'
import { ArrowLeft, CreditCard, TrendingDown, Calendar, Percent, Target } from 'lucide-react'
import { hasFeature } from '@/lib/permissions.ts'
import { Button } from '@/components/ui/Button.tsx'
import { Badge } from '@/components/ui/Badge.tsx'
import { Card, CardHeader, CardTitle } from '@/components/ui/Card.tsx'
import { KPICard } from '@/components/data/KPICard.tsx'
import { ProgressBar } from '@/components/ui/ProgressBar.tsx'
import { Skeleton } from '@/components/ui/Skeleton.tsx'
import { useLiability, useLiabilityPayments, useLiabilityCalculations, usePayoffProjection, useCloseLiability, useRestructureLiability, useCCStatements, useCCEmis } from '@/hooks/useLiabilities.ts'
import { useRecurringRules } from '@/hooks/useRecurring.ts'
import { GoalSeekSection } from '@/components/instruments/GoalSeekSection.tsx'
import { CloseInstrumentDialog } from '@/components/instruments/CloseInstrumentDialog.tsx'
import { RestructureDialog } from '@/components/instruments/RestructureDialog.tsx'
import { CCPayBillDialog } from '@/components/instruments/CCPayBillDialog.tsx'
import { SlideOver } from '@/components/ui/SlideOver.tsx'
import { RepaymentSchedule } from '@/components/instruments/RepaymentSchedule.tsx'
import { formatCurrency, formatDate } from '@/lib/formatters.ts'
import { LIABILITY_TYPE_LABELS, LIABILITY_CLOSURE_REASONS } from '@/types/liability.ts'
import { liabilityFieldDefs } from '@/schemas/metadata/fieldDefs.ts'
import type { MetadataSchema } from '@/components/form/MetadataFormFields.tsx'

export function LiabilityDetailPage() {
  const { id } = useParams<{ id: string }>()
  const navigate = useNavigate()
  const { data: liability, isLoading } = useLiability(id!)
  const { data: payments } = useLiabilityPayments(id!)
  const { data: calculations } = useLiabilityCalculations(id!)
  const { data: payoff } = usePayoffProjection(id!)
  const { data: linkedRulesData } = useRecurringRules({ linked_liability: id })
  const isCC = liability?.liability_type === 'credit_card'
  const { data: ccStatementsData } = useCCStatements(isCC ? id! : '')
  const { data: ccEmisData } = useCCEmis(isCC ? id! : '')
  const [payBillOpen, setPayBillOpen] = useState(false)
  const [closeOpen, setCloseOpen] = useState(false)
  const [restructureOpen, setRestructureOpen] = useState(false)
  const [goalSeekOpen, setGoalSeekOpen] = useState(false)
  const [scheduleOpen, setScheduleOpen] = useState(false)
  const closeMutation = useCloseLiability()
  const restructureMutation = useRestructureLiability()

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

  if (!liability) {
    return (
      <div className="page-container">
        <p className="text-gray-500">Liability not found.</p>
        <Button variant="outline" onClick={() => navigate('/liabilities')} className="mt-4">
          Back to Liabilities
        </Button>
      </div>
    )
  }

  const original = parseFloat(liability.original_amount)
  const current = parseFloat(liability.current_balance)
  const paidOff = original - current
  const progress = original > 0 ? (paidOff / original) * 100 : 0
  const paymentList = payments ?? []
  const linkedRules = linkedRulesData?.results ?? []
  const fieldDefs: MetadataSchema = liabilityFieldDefs[liability.liability_type] ?? {}
  const ccStatements = Array.isArray(ccStatementsData) ? ccStatementsData : ccStatementsData?.results ?? []
  const ccEmis = Array.isArray(ccEmisData) ? ccEmisData : ccEmisData?.results ?? []
  const creditLimit = isCC ? parseFloat(String(liability.metadata?.credit_limit ?? liability.original_amount)) : 0
  const availableCredit = creditLimit - current
  const latestStatement = ccStatements.length > 0 ? ccStatements[0] : null
  const minimumDue = latestStatement ? parseFloat(latestStatement.minimum_due) : (isCC ? Math.max(current * 0.05, 100) : 0)

  return (
    <div className="page-container">
      {/* Header */}
      <div className="mb-6">
        <button
          onClick={() => navigate('/liabilities')}
          className="mb-3 flex items-center gap-1 text-sm text-gray-500 hover:text-gray-700"
        >
          <ArrowLeft className="h-4 w-4" /> Back to Liabilities
        </button>
        <div className="flex items-start justify-between">
          <div>
            <h1 className="text-2xl font-bold text-gray-900">{liability.name}</h1>
            <div className="mt-1 flex items-center gap-2">
              <Badge variant="info">
                {LIABILITY_TYPE_LABELS[liability.liability_type] || liability.liability_type}
              </Badge>
              <Badge variant={liability.is_active ? 'success' : 'default'}>
                {liability.is_active ? 'Active' : 'Closed'}
              </Badge>
              {liability.lender_name && (
                <span className="text-sm text-gray-500">{liability.lender_name}</span>
              )}
            </div>
            {liability.closure_reason && (
              <p className="mt-1 text-sm text-gray-500">
                Closed: {liability.closure_reason.replace(/_/g, ' ')}{' '}
                {liability.closed_at && `on ${formatDate(liability.closed_at)}`}
              </p>
            )}
          </div>
          {liability.is_active && (
            <div className="flex gap-2">
              {isCC && (
                <Button onClick={() => setPayBillOpen(true)}>Pay Bill</Button>
              )}
              {!isCC && hasFeature('simulation') && (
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
        {isCC ? (
          <>
            <KPICard
              title="Credit Limit"
              value={formatCurrency(creditLimit)}
              icon={CreditCard}
              iconColor="text-primary-600"
              iconBg="bg-primary-50"
            />
            <KPICard
              title="Outstanding"
              value={formatCurrency(current)}
              icon={TrendingDown}
              iconColor="text-danger-600"
              iconBg="bg-danger-50"
            />
            <KPICard
              title="Available Credit"
              value={formatCurrency(availableCredit)}
              icon={Calendar}
              iconColor="text-success-600"
              iconBg="bg-success-50"
            />
            <KPICard
              title="Minimum Due"
              value={current > 0 ? formatCurrency(minimumDue) : '\u2014'}
              icon={Percent}
              iconColor="text-warning-600"
              iconBg="bg-warning-50"
            />
          </>
        ) : (
          <>
            <KPICard
              title="Original Amount"
              value={formatCurrency(original)}
              icon={CreditCard}
              iconColor="text-primary-600"
              iconBg="bg-primary-50"
            />
            <KPICard
              title="Outstanding"
              value={formatCurrency(current)}
              icon={TrendingDown}
              iconColor="text-danger-600"
              iconBg="bg-danger-50"
            />
            <KPICard
              title="EMI"
              value={liability.emi_amount ? `${formatCurrency(parseFloat(liability.emi_amount))}/mo` : '\u2014'}
              icon={Calendar}
              iconColor="text-warning-600"
              iconBg="bg-warning-50"
            />
            <KPICard
              title="Interest Rate"
              value={`${parseFloat(liability.interest_rate)}% p.a.`}
              icon={Percent}
              iconColor="text-accent-600"
              iconBg="bg-accent-50"
            />
          </>
        )}
      </div>

      {/* Progress */}
      <div className="mb-6">
        <div className="mb-1 flex justify-between text-sm">
          <span className="text-gray-500">Repayment Progress</span>
          <span className="font-medium">{progress.toFixed(1)}% paid</span>
        </div>
        <ProgressBar
          value={progress}
          color={progress > 75 ? 'success' : progress > 50 ? 'accent' : 'warning'}
        />
        <div className="mt-1 flex justify-between text-xs text-gray-500">
          <span>Paid: {formatCurrency(paidOff)}</span>
          <span>Remaining: {formatCurrency(current)}</span>
        </div>
      </div>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
        <div className="space-y-6 lg:col-span-2">
          {/* Metadata */}
          {Object.keys(fieldDefs).length > 0 &&
            liability.metadata &&
            Object.keys(liability.metadata).length > 0 && (
              <Card>
                <CardHeader>
                  <CardTitle>Details</CardTitle>
                </CardHeader>
                <div className="px-6 pb-6">
                  <div className="grid grid-cols-2 gap-x-6 gap-y-3">
                    {Object.entries(fieldDefs).map(([key, def]) => {
                      const val = liability.metadata[key]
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
                </div>
              </Card>
            )}

          {/* Payment History */}
          <Card>
            <CardHeader>
              <CardTitle>Payment History</CardTitle>
            </CardHeader>
            <div className="px-6 pb-6">
              {paymentList.length === 0 ? (
                <p className="text-sm text-gray-500">No payments recorded yet.</p>
              ) : (
                <div className="overflow-x-auto">
                  <table className="w-full text-sm">
                    <thead>
                      <tr className="border-b text-left text-xs text-gray-500">
                        <th className="pb-2">Date</th>
                        <th className="pb-2 text-right">Amount</th>
                        <th className="pb-2 text-right">Principal</th>
                        <th className="pb-2 text-right">Interest</th>
                        <th className="pb-2">Notes</th>
                      </tr>
                    </thead>
                    <tbody>
                      {paymentList.map((pmt: any) => (
                        <tr key={pmt.id} className="border-b last:border-0">
                          <td className="py-2">{formatDate(pmt.date)}</td>
                          <td className="py-2 text-right">{formatCurrency(parseFloat(pmt.amount))}</td>
                          <td className="py-2 text-right text-green-600">
                            {formatCurrency(parseFloat(pmt.principal_amount))}
                          </td>
                          <td className="py-2 text-right text-red-600">
                            {formatCurrency(parseFloat(pmt.interest_amount))}
                          </td>
                          <td className="py-2 text-gray-500">{pmt.notes || '\u2014'}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </div>
          </Card>

          {/* CC Statements */}
          {isCC && ccStatements.length > 0 && (
            <Card>
              <CardHeader>
                <CardTitle>Statements</CardTitle>
              </CardHeader>
              <div className="px-6 pb-6">
                <div className="overflow-x-auto">
                  <table className="w-full text-sm">
                    <thead>
                      <tr className="border-b text-left text-xs text-gray-500">
                        <th className="pb-2">Statement Date</th>
                        <th className="pb-2">Due Date</th>
                        <th className="pb-2 text-right">Total Due</th>
                        <th className="pb-2 text-right">Min Due</th>
                        <th className="pb-2 text-right">Paid</th>
                        <th className="pb-2">Status</th>
                      </tr>
                    </thead>
                    <tbody>
                      {ccStatements.map((stmt: any) => (
                        <tr key={stmt.id} className="border-b last:border-0">
                          <td className="py-2">{formatDate(stmt.statement_date)}</td>
                          <td className="py-2">{formatDate(stmt.due_date)}</td>
                          <td className="py-2 text-right">{formatCurrency(parseFloat(stmt.total_due))}</td>
                          <td className="py-2 text-right text-amber-600">{formatCurrency(parseFloat(stmt.minimum_due))}</td>
                          <td className="py-2 text-right text-green-600">{formatCurrency(parseFloat(stmt.amount_paid))}</td>
                          <td className="py-2">
                            <Badge
                              variant={
                                stmt.status === 'paid' ? 'success'
                                  : stmt.status === 'overdue' ? 'danger'
                                  : stmt.status === 'partial' ? 'warning'
                                  : 'default'
                              }
                            >
                              {stmt.status}
                            </Badge>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>
            </Card>
          )}
        </div>

        {/* Right sidebar */}
        <div className="space-y-6">
          {/* Payoff Projection */}
          {payoff && (
            <Card>
              <CardHeader>
                <CardTitle>Payoff Projection</CardTitle>
              </CardHeader>
              <div className="px-6 pb-6">
                <div className="space-y-3">
                  {payoff.months_to_payoff && (
                    <div>
                      <p className="text-xs text-gray-500">Months to Payoff</p>
                      <p className="text-sm font-medium text-gray-900">{payoff.months_to_payoff}</p>
                    </div>
                  )}
                  {payoff.total_interest && (
                    <div>
                      <p className="text-xs text-gray-500">Total Interest</p>
                      <p className="text-sm font-medium text-red-600">
                        {formatCurrency(parseFloat(payoff.total_interest))}
                      </p>
                    </div>
                  )}
                  {payoff.payoff_date && (
                    <div>
                      <p className="text-xs text-gray-500">Payoff Date</p>
                      <p className="text-sm font-medium text-gray-900">{formatDate(payoff.payoff_date)}</p>
                    </div>
                  )}
                </div>
              </div>
            </Card>
          )}

          {/* Calculations */}
          {calculations && Object.keys(calculations).length > 0 && (
            <Card>
              <CardHeader>
                <CardTitle>Calculations</CardTitle>
              </CardHeader>
              <div className="px-6 pb-6">
                <div className="space-y-3">
                  {Object.entries(calculations).map(([key, val]) => {
                    if (val === null || val === undefined || typeof val === 'object') return null
                    const label = key
                      .replace(/_/g, ' ')
                      .replace(/\b\w/g, (c) => c.toUpperCase())
                    return (
                      <div key={key}>
                        <p className="text-xs text-gray-500">{label}</p>
                        <p className="text-sm font-medium text-gray-900">
                          {typeof val === 'number' ? formatCurrency(val) : String(val)}
                        </p>
                      </div>
                    )
                  })}
                </div>
              </div>
            </Card>
          )}

          {/* Linked Recurring Rules */}
          {linkedRules.length > 0 && (
            <Card>
              <CardHeader>
                <CardTitle>Linked EMI Rules</CardTitle>
              </CardHeader>
              <div className="px-6 pb-6">
                <div className="space-y-2">
                  {linkedRules.map((rule: any) => (
                    <div
                      key={rule.id}
                      className="flex items-center justify-between rounded-lg border border-gray-200 p-3"
                    >
                      <div>
                        <p className="text-sm font-medium text-gray-900">{rule.name}</p>
                        <p className="text-xs text-gray-500">
                          {rule.frequency} &middot; {formatCurrency(parseFloat(rule.amount))}
                        </p>
                      </div>
                      <Badge
                        variant={
                          rule.status === 'active'
                            ? 'success'
                            : rule.status === 'paused'
                              ? 'warning'
                              : 'default'
                        }
                      >
                        {rule.status}
                      </Badge>
                    </div>
                  ))}
                </div>
              </div>
            </Card>
          )}

          {/* CC EMIs */}
          {isCC && ccEmis.length > 0 && (
            <Card>
              <CardHeader>
                <CardTitle>Active EMIs on Card</CardTitle>
              </CardHeader>
              <div className="px-6 pb-6">
                <div className="space-y-2">
                  {ccEmis.map((emi: any) => (
                    <div
                      key={emi.id}
                      className="rounded-lg border border-gray-200 p-3"
                    >
                      <p className="text-sm font-medium text-gray-900">{emi.purchase_description}</p>
                      <div className="mt-1 flex items-center gap-3 text-xs text-gray-500">
                        <span>Amount: {formatCurrency(parseFloat(emi.amount))}</span>
                        <span>{emi.tenure_months}mo</span>
                        {emi.emi_amount && <span>EMI: {formatCurrency(parseFloat(emi.emi_amount))}</span>}
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            </Card>
          )}

          {/* Info */}
          <Card>
            <CardHeader>
              <CardTitle>Info</CardTitle>
            </CardHeader>
            <div className="px-6 pb-6">
              <div className="space-y-2 text-sm">
                {liability.start_date && (
                  <div>
                    <span className="text-gray-500">Start Date:</span>{' '}
                    <span className="font-medium">{formatDate(liability.start_date)}</span>
                  </div>
                )}
                {liability.end_date && (
                  <div>
                    <span className="text-gray-500">End Date:</span>{' '}
                    <span className="font-medium">{formatDate(liability.end_date)}</span>
                  </div>
                )}
                {liability.tenure_months && (
                  <div>
                    <span className="text-gray-500">Tenure:</span>{' '}
                    <span className="font-medium">{liability.tenure_months} months</span>
                  </div>
                )}
                <div>
                  <span className="text-gray-500">Created:</span>{' '}
                  <span className="font-medium">{formatDate(liability.created_at)}</span>
                </div>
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
          instrumentType="liability"
          instrumentName={liability.name}
          currentValues={{
            emi_amount: liability.emi_amount,
            interest_rate: liability.interest_rate,
            tenure_months: liability.tenure_months,
          }}
          hasLinkedRules={linkedRules.some((r: any) => r.status === 'active')}
          onConfirm={(data) => {
            restructureMutation.mutate({ id: liability.id, data }, { onSuccess: () => setRestructureOpen(false) })
          }}
          isPending={restructureMutation.isPending}
        />
      )}

      {/* Close dialog */}
      {closeOpen && (
        <CloseInstrumentDialog
          open={closeOpen}
          onOpenChange={setCloseOpen}
          instrumentName={liability.name}
          instrumentType="liability"
          instrumentId={liability.id}
          closureReasons={
            LIABILITY_CLOSURE_REASONS[liability.liability_type] || [
              { value: 'other', label: 'Other' },
            ]
          }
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
              { id: liability.id, data },
              {
                onSuccess: () => {
                  setCloseOpen(false)
                  navigate('/liabilities')
                },
              },
            )
          }}
          isPending={closeMutation.isPending}
        />
      )}

      {/* CC Pay Bill Dialog */}
      {payBillOpen && liability && isCC && (
        <CCPayBillDialog
          open={payBillOpen}
          onOpenChange={setPayBillOpen}
          liabilityId={liability.id}
          liabilityName={liability.name}
          currentBalance={parseFloat(liability.current_balance)}
          latestStatement={ccStatements[0] || null}
        />
      )}

      {/* Goal Seek SlideOver */}
      {liability.is_active && (
        <SlideOver open={goalSeekOpen} onOpenChange={setGoalSeekOpen} title="Goal Seek Calculator" description={liability.name}>
          <GoalSeekSection
            instrumentType="liability"
            instrumentSubType={liability.liability_type}
            instrumentId={liability.id}
            instrumentName={liability.name}
            bare
          />
        </SlideOver>
      )}

      {/* Repayment Schedule SlideOver */}
      {liability.is_active && !isCC && (
        <RepaymentSchedule
          open={scheduleOpen}
          onOpenChange={setScheduleOpen}
          liabilityId={liability.id}
          liabilityName={liability.name}
          liabilityType={liability.liability_type}
        />
      )}
    </div>
  )
}
