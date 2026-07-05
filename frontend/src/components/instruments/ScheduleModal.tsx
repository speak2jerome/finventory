import { Fragment, useEffect, useState } from 'react'
import { SimulationPanel } from './SimulationPanel.tsx'

interface ScheduleColumn {
  key: string
  label: string
  align?: 'left' | 'right' | 'center'
  format?: (value: unknown, row: Record<string, unknown>) => string
}

interface ScheduleModalProps {
  open: boolean
  onOpenChange: (open: boolean) => void
  title: string
  subtitle: string
  columns: ScheduleColumn[]
  data: Record<string, unknown>[]
  summary?: Record<string, { label: string; value: string | number; color?: string }>
  reconciliation?: { simulated_closing: number; actual_opening: number; adjustment: number; reason: string } | null
  instrumentType?: 'liability' | 'investment'
  instrumentSubType?: string
  instrumentId?: string
  onSimulationData?: (data: any) => void
}

const inrFmt = new Intl.NumberFormat('en-IN', { style: 'currency', currency: 'INR', maximumFractionDigits: 0 })

const FLAG_STYLES: Record<string, string> = {
  prepayment: 'bg-green-100 text-green-700',
  partial_payment: 'bg-amber-100 text-amber-700',
  missing_emi: 'bg-red-100 text-red-700',
  rate_change: 'bg-blue-100 text-blue-700',
}

function rowBgClass(row: Record<string, unknown>): string {
  const flags = row.flags as string[] | undefined
  if (row.adjustment != null && row.adjustment !== 0) return 'bg-amber-50 border-l-4 border-amber-400'
  if (flags && flags.includes('missing_emi')) return 'bg-red-50 border-l-4 border-red-300'
  switch (row.source) {
    case 'simulated': return 'bg-blue-50/60'
    case 'actual': return 'bg-white'
    case 'projected': return 'bg-gray-50 text-gray-400'
    default: return ''
  }
}

const SIMULATABLE_LIABILITIES = new Set(['home_loan', 'lap', 'vehicle_loan', 'education_loan', 'personal_loan', 'gold_loan', 'loan_against_securities'])
const SIMULATABLE_INVESTMENTS = new Set([
  'sip', 'recurring_deposit', 'fixed_deposit', 'ppf',
  'corporate_bond', 'govt_bond', 'sgb',
  'stock', 'mutual_fund', 'crypto', 'digital_gold', 'reit', 'invit',
])

export function ScheduleModal({ open, onOpenChange, title, subtitle, columns, data, summary, reconciliation, instrumentType, instrumentSubType, instrumentId, onSimulationData }: ScheduleModalProps) {
  const [simulateMode, setSimulateMode] = useState(false)
  // Close on Escape
  useEffect(() => {
    if (!open) return
    const handler = (e: KeyboardEvent) => {
      if (e.key === 'Escape') onOpenChange(false)
    }
    document.addEventListener('keydown', handler)
    return () => document.removeEventListener('keydown', handler)
  }, [open, onOpenChange])

  if (!open) return null

  return (
    <>
    {/* Full-screen backdrop (dims sidebar too) */}
    <div className="fixed inset-0 z-50 bg-black/50" onClick={() => onOpenChange(false)} />
    {/* Centering container offset by sidebar width */}
    <div className="fixed inset-0 left-64 z-50 flex items-center justify-center p-4" onClick={() => onOpenChange(false)}>
      <div
        className="w-full max-w-[calc(80vw-4rem)] max-h-[85vh] bg-white rounded-xl shadow-2xl flex flex-col"
        onClick={(e) => e.stopPropagation()}
      >
        {/* Header */}
        <div className="flex items-start justify-between px-6 pt-5 pb-4 border-b border-gray-200">
          <div>
            <h2 className="text-lg font-semibold text-gray-900">{title}</h2>
            <p className="text-sm text-gray-500 mt-0.5">{subtitle}</p>
          </div>
          <div className="flex items-center gap-2">
            {instrumentId && instrumentSubType && (
              (instrumentType === 'liability' ? SIMULATABLE_LIABILITIES.has(instrumentSubType) : SIMULATABLE_INVESTMENTS.has(instrumentSubType))
            ) && (
              <button
                onClick={() => setSimulateMode(!simulateMode)}
                className={`px-3 py-1 rounded-lg text-sm font-medium transition-colors ${
                  simulateMode ? 'bg-purple-600 text-white' : 'bg-gray-100 text-gray-700 hover:bg-gray-200'
                }`}
              >
                {simulateMode ? 'Exit Simulation' : 'Simulate'}
              </button>
            )}
          <button
            onClick={() => onOpenChange(false)}
            className="rounded-lg p-1.5 text-gray-400 hover:bg-gray-100 hover:text-gray-600 transition-colors"
          >
            <svg className="h-5 w-5" fill="none" viewBox="0 0 24 24" strokeWidth={2} stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" d="M6 18L18 6M6 6l12 12" />
            </svg>
          </button>
          </div>
        </div>

        {/* Segment legend */}
        <div className="flex items-center gap-5 px-6 py-3 text-xs text-gray-600 border-b border-gray-100">
          <span className="flex items-center gap-1.5">
            <span className="inline-block h-2.5 w-2.5 rounded-full bg-blue-400" />
            Simulated
          </span>
          <span className="flex items-center gap-1.5">
            <span className="inline-block h-2.5 w-2.5 rounded-full bg-green-400" />
            Actual
          </span>
          <span className="flex items-center gap-1.5">
            <span className="inline-block h-2.5 w-2.5 rounded-full bg-gray-300" />
            Projected
          </span>
        </div>

        {/* Simulation Panel */}
        {simulateMode && instrumentId && instrumentType && (
          <SimulationPanel
            instrumentType={instrumentType}
            instrumentSubType={instrumentSubType}
            instrumentId={instrumentId}
            onSimulationResult={(simData) => {
              onSimulationData?.(simData)
            }}
            onClose={() => setSimulateMode(false)}
          />
        )}

        {/* Summary cards */}
        {summary && Object.keys(summary).length > 0 && (
          <div className="px-6 py-4 border-b border-gray-100">
            <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
              {Object.entries(summary).map(([key, item]) => (
                <div key={key} className="rounded-lg border border-gray-200 bg-gray-50/50 px-4 py-3">
                  <p className="text-xs font-medium text-gray-500 uppercase tracking-wide">{item.label}</p>
                  <p className={`text-lg font-semibold mt-0.5 ${item.color || 'text-gray-900'}`}>
                    {item.value}
                  </p>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* Reconciliation alert */}
        {reconciliation && reconciliation.adjustment !== 0 && (
          <div className="mx-6 mt-3 rounded-lg bg-amber-50 border border-amber-200 px-4 py-3">
            <p className="text-sm font-medium text-amber-800">
              Reconciliation Adjustment: {inrFmt.format(reconciliation.adjustment)}
            </p>
            <p className="text-xs text-amber-600 mt-1">
              Simulated closing: {inrFmt.format(reconciliation.simulated_closing)} | Actual opening: {inrFmt.format(reconciliation.actual_opening)}
              {reconciliation.reason && ` — ${reconciliation.reason}`}
            </p>
          </div>
        )}

        {/* Scrollable table */}
        <div className="flex-1 overflow-auto px-6 py-3">
          {data.length === 0 ? (
            <p className="text-sm text-gray-500 py-8 text-center">No schedule data available.</p>
          ) : (
            <table className="w-full text-sm">
              <thead className="bg-gray-900 text-white text-xs font-semibold uppercase tracking-wider sticky top-0 z-10">
                <tr>
                  {columns.map((col) => (
                    <th
                      key={col.key}
                      className={`px-3 py-2.5 ${
                        col.align === 'right' ? 'text-right' : col.align === 'center' ? 'text-center' : 'text-left'
                      }`}
                    >
                      {col.label}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {data.map((row, idx) => {
                  const prevSource = idx > 0 ? data[idx - 1].source : null
                  const curSource = row.source as string | undefined
                  const showDivider = Boolean(curSource && prevSource && curSource !== prevSource)

                  const flags = (row.flags as string[]) || []

                  return (
                    <Fragment key={idx}>
                      {showDivider && (
                        <tr>
                          <td colSpan={columns.length} className="px-3 py-1.5 bg-gray-100 text-[10px] font-semibold uppercase tracking-widest text-gray-500">
                            {curSource}
                          </td>
                        </tr>
                      )}
                      <tr className={`border-b border-gray-100 ${rowBgClass(row)}`}>
                        {columns.map((col, colIdx) => {
                          const raw = row[col.key]
                          const formatted = col.format ? col.format(raw, row) : (raw != null ? String(raw) : '-')
                          return (
                            <td
                              key={col.key}
                              className={`px-3 py-2 ${
                                col.align === 'right' ? 'text-right' : col.align === 'center' ? 'text-center' : 'text-left'
                              }`}
                            >
                              <span>{formatted}</span>
                              {/* Flag badges on first column */}
                              {colIdx === 0 && flags.length > 0 && (
                                <span className="ml-2 inline-flex gap-1">
                                  {flags.map((flag) => (
                                    <span
                                      key={flag}
                                      className={`inline-block rounded-full px-1.5 py-0.5 text-[10px] font-medium ${FLAG_STYLES[flag] || 'bg-gray-100 text-gray-600'}`}
                                    >
                                      {flag.replace(/_/g, ' ')}
                                    </span>
                                  ))}
                                </span>
                              )}
                            </td>
                          )
                        })}
                      </tr>
                    </Fragment>
                  )
                })}
              </tbody>
            </table>
          )}
        </div>
      </div>
    </div>
    </>
  )
}
