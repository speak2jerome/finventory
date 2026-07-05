import { useState } from 'react'
import { ScheduleModal } from './ScheduleModal.tsx'
import { useInvestmentSchedule } from '@/hooks/useInvestments.ts'

interface InvestmentScheduleProps {
  open: boolean
  onOpenChange: (open: boolean) => void
  holdingId: string
  holdingName: string
  investmentType: string
}

function fmt(n: number) {
  return new Intl.NumberFormat('en-IN', { style: 'currency', currency: 'INR', maximumFractionDigits: 0 }).format(n)
}

function fmtDate(v: unknown) {
  return v ? new Date(v as string).toLocaleDateString('en-IN', { month: 'short', year: '2-digit' }) : '-'
}

function getColumns(investmentType: string) {
  switch (investmentType) {
    case 'sip':
      return [
        { key: 'month_num', label: '#', align: 'center' as const },
        { key: 'date', label: 'Date', format: fmtDate },
        { key: 'installment', label: 'Installment', align: 'right' as const, format: (v: unknown) => fmt(v as number) },
        { key: 'units', label: 'Units', align: 'right' as const, format: (v: unknown) => (v as number) > 0 ? (v as number).toFixed(2) : '-' },
        { key: 'nav', label: 'NAV', align: 'right' as const, format: (v: unknown) => (v as number) > 0 ? fmt(v as number) : '-' },
        { key: 'cumulative_invested', label: 'Cum. Invested', align: 'right' as const, format: (v: unknown) => fmt(v as number) },
        { key: 'cumulative_units', label: 'Cum. Units', align: 'right' as const, format: (v: unknown) => (v as number) > 0 ? (v as number).toFixed(2) : '-' },
      ]

    case 'fixed_deposit':
      return [
        { key: 'period', label: 'Period', align: 'center' as const },
        { key: 'date', label: 'Date', format: fmtDate },
        { key: 'opening_balance', label: 'Opening', align: 'right' as const, format: (v: unknown) => fmt(v as number) },
        { key: 'interest_accrued', label: 'Interest', align: 'right' as const, format: (v: unknown) => fmt(v as number) },
        { key: 'closing_balance', label: 'Closing', align: 'right' as const, format: (v: unknown) => fmt(v as number) },
      ]

    case 'stock':
    case 'mutual_fund':
    case 'crypto':
      return [
        { key: 'date', label: 'Date', format: fmtDate },
        { key: 'action', label: 'Action', format: (v: unknown) => v ? String(v).charAt(0).toUpperCase() + String(v).slice(1) : '-' },
        { key: 'amount', label: 'Amount', align: 'right' as const, format: (v: unknown) => fmt(v as number) },
        { key: 'units', label: 'Units', align: 'right' as const, format: (v: unknown) => v ? (v as number).toFixed(2) : '-' },
        { key: 'price_per_unit', label: 'Price/Unit', align: 'right' as const, format: (v: unknown) => v ? fmt(v as number) : '-' },
        { key: 'running_units', label: 'Running Units', align: 'right' as const, format: (v: unknown) => v ? (v as number).toFixed(2) : '-' },
        { key: 'running_invested', label: 'Running Invested', align: 'right' as const, format: (v: unknown) => v != null ? fmt(v as number) : '-' },
      ]

    case 'bond':
      return [
        { key: 'period', label: 'Period', align: 'center' as const },
        { key: 'coupon_date', label: 'Coupon Date', format: fmtDate },
        { key: 'coupon_amount', label: 'Coupon Amount', align: 'right' as const, format: (v: unknown) => fmt(v as number) },
      ]

    case 'rd':
    case 'recurring_deposit':
      return [
        { key: 'month_num', label: '#', align: 'center' as const },
        { key: 'date', label: 'Date', format: fmtDate },
        { key: 'deposit', label: 'Deposit', align: 'right' as const, format: (v: unknown) => fmt(v as number) },
        { key: 'interest', label: 'Interest', align: 'right' as const, format: (v: unknown) => fmt(v as number) },
        { key: 'cumulative_deposit', label: 'Cum. Deposit', align: 'right' as const, format: (v: unknown) => fmt(v as number) },
        { key: 'cumulative_balance', label: 'Cum. Balance', align: 'right' as const, format: (v: unknown) => fmt(v as number) },
      ]

    case 'ppf':
      return [
        { key: 'year', label: 'Year', align: 'center' as const },
        { key: 'financial_year', label: 'FY' },
        { key: 'contribution', label: 'Contribution', align: 'right' as const, format: (v: unknown) => fmt(v as number) },
        { key: 'interest', label: 'Interest', align: 'right' as const, format: (v: unknown) => fmt(v as number) },
        { key: 'closing_balance', label: 'Closing', align: 'right' as const, format: (v: unknown) => fmt(v as number) },
      ]

    default:
      return [
        { key: 'date', label: 'Date', format: fmtDate },
        { key: 'action', label: 'Action', format: (v: unknown) => v ? String(v) : '-' },
        { key: 'amount', label: 'Amount', align: 'right' as const, format: (v: unknown) => fmt(v as number) },
      ]
  }
}

export function InvestmentSchedule({ open, onOpenChange, holdingId, holdingName, investmentType }: InvestmentScheduleProps) {
  const { data, isLoading } = useInvestmentSchedule(holdingId, open)
  const [simData, setSimData] = useState<any>(null)

  const columns = getColumns(investmentType)

  const activeData = simData?.schedule ?? data?.schedule ?? []
  const activeSummary = simData?.summary ?? data?.summary

  const summary = activeSummary ? {
    total_invested: { label: 'Total Invested', value: fmt(activeSummary.total_invested) },
    current_value: { label: 'Current Value', value: fmt(activeSummary.current_value) },
    returns: {
      label: 'Returns',
      value: fmt(activeSummary.returns),
      color: activeSummary.returns >= 0 ? 'text-green-600' : 'text-red-600',
    },
    return_pct: {
      label: 'Return %',
      value: `${activeSummary.return_pct}%`,
      color: activeSummary.return_pct >= 0 ? 'text-green-600' : 'text-red-600',
    },
  } : undefined

  if (isLoading) {
    return (
      <ScheduleModal
        open={open}
        onOpenChange={onOpenChange}
        title="Investment Schedule"
        subtitle={holdingName}
        columns={columns}
        data={[]}
        summary={undefined}
        reconciliation={null}
        instrumentType="investment"
        instrumentSubType={investmentType}
        instrumentId={holdingId}
        onSimulationData={setSimData}
      />
    )
  }

  return (
    <ScheduleModal
      open={open}
      onOpenChange={onOpenChange}
      title={simData ? 'Investment Schedule (Simulated)' : 'Investment Schedule'}
      subtitle={holdingName}
      columns={columns}
      data={activeData}
      summary={summary}
      reconciliation={simData ? null : (data?.reconciliation ?? null)}
      instrumentType="investment"
      instrumentSubType={investmentType}
      instrumentId={holdingId}
      onSimulationData={setSimData}
    />
  )
}
