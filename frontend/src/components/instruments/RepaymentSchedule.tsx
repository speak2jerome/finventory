import { useState } from 'react'
import { ScheduleModal } from './ScheduleModal.tsx'
import { useRepaymentSchedule } from '@/hooks/useLiabilities.ts'

interface RepaymentScheduleProps {
  open: boolean
  onOpenChange: (open: boolean) => void
  liabilityId: string
  liabilityName: string
  liabilityType?: string
}

function fmt(n: number) {
  return new Intl.NumberFormat('en-IN', { style: 'currency', currency: 'INR', maximumFractionDigits: 0 }).format(n)
}

export function RepaymentSchedule({ open, onOpenChange, liabilityId, liabilityName, liabilityType }: RepaymentScheduleProps) {
  const { data, isLoading } = useRepaymentSchedule(liabilityId, open)
  const [simData, setSimData] = useState<any>(null)

  const columns = [
    { key: 'month_num', label: '#', align: 'center' as const },
    { key: 'date', label: 'Date', format: (v: unknown) => v ? new Date(v as string).toLocaleDateString('en-IN', { month: 'short', year: '2-digit' }) : '-' },
    { key: 'opening_balance', label: 'Opening', align: 'right' as const, format: (v: unknown) => fmt(v as number) },
    { key: 'emi', label: 'EMI', align: 'right' as const, format: (v: unknown) => fmt(v as number) },
    { key: 'principal', label: 'Principal', align: 'right' as const, format: (v: unknown) => fmt(v as number) },
    { key: 'interest', label: 'Interest', align: 'right' as const, format: (v: unknown) => fmt(v as number) },
    { key: 'closing_balance', label: 'Closing', align: 'right' as const, format: (v: unknown) => fmt(v as number) },
  ]

  const activeData = simData?.schedule ?? data?.schedule ?? []
  const activeSummary = simData?.summary ?? data?.summary

  const summary = activeSummary ? {
    total_paid: { label: 'Total Paid', value: fmt(activeSummary.total_paid) },
    total_interest: { label: 'Total Interest', value: fmt(activeSummary.total_interest), color: 'text-red-600' },
    months: { label: 'Schedule', value: `${activeSummary.months_simulated ?? 0}s + ${activeSummary.months_actual ?? 0}a + ${activeSummary.months_projected ?? 0}p` },
    payoff: { label: 'Payoff Date', value: activeSummary.projected_payoff_date ? new Date(activeSummary.projected_payoff_date).toLocaleDateString('en-IN', { month: 'short', year: 'numeric' }) : 'N/A' },
  } : undefined

  if (isLoading) {
    return (
      <ScheduleModal
        open={open}
        onOpenChange={onOpenChange}
        title="Repayment Schedule"
        subtitle={liabilityName}
        columns={columns}
        data={[]}
        summary={undefined}
        reconciliation={null}
        instrumentType="liability"
        instrumentSubType={liabilityType}
        instrumentId={liabilityId}
        onSimulationData={setSimData}
      />
    )
  }

  return (
    <ScheduleModal
      open={open}
      onOpenChange={onOpenChange}
      title={simData ? 'Repayment Schedule (Simulated)' : 'Repayment Schedule'}
      subtitle={liabilityName}
      columns={columns}
      data={activeData}
      summary={summary}
      reconciliation={simData ? null : (data?.reconciliation ?? null)}
      instrumentType="liability"
      instrumentSubType={liabilityType}
      instrumentId={liabilityId}
      onSimulationData={setSimData}
    />
  )
}
