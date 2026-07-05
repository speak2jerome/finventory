import { useState, useEffect, useRef } from 'react'
import { liabilitiesApi } from '@/lib/api/endpoints/liabilities.ts'
import { investmentsApi } from '@/lib/api/endpoints/investments.ts'

interface TimelineChange {
  id: string
  date: string
  emi_amount: string
  interest_rate: string
  lump_sum: string
}

interface SimulationResult {
  comparison: {
    original_payoff_date: string | null
    simulated_payoff_date: string | null
    original_total_interest: number
    simulated_total_interest: number
    interest_saved: number
    months_saved: number
    original_months: number
    simulated_months: number
    // Investment simulation fields
    original_maturity_value?: number
    simulated_maturity_value?: number
    original_total_invested?: number
    simulated_total_invested?: number
    additional_corpus?: number
  }
  schedule: Record<string, unknown>[]
  summary: Record<string, unknown>
}

interface SimulationPanelProps {
  instrumentType: 'liability' | 'investment'
  instrumentSubType?: string
  instrumentId: string
  onSimulationResult: (data: SimulationResult) => void
  onClose: () => void
}

// Field config per instrument sub-type
function getFieldConfig(instrumentType: string, subType?: string) {
  if (instrumentType === 'liability') {
    return { field1: 'EMI Amount', field2: 'Interest Rate %', field3: 'Lump Sum Prepayment', showField2: true }
  }
  switch (subType) {
    case 'sip':
      return { field1: 'SIP Amount', field2: 'Step-up %', field3: 'Lump Sum Investment', showField2: true }
    case 'recurring_deposit':
      return { field1: 'Monthly Deposit', field2: '', field3: 'Lump Sum Deposit', showField2: false }
    case 'fixed_deposit':
      return { field1: '', field2: 'Interest Rate %', field3: 'Additional Deposit / Withdrawal (-)', showField2: true }
    case 'ppf':
      return { field1: 'Annual Contribution', field2: 'Interest Rate %', field3: '', showField2: true }
    case 'corporate_bond': case 'govt_bond': case 'sgb':
      return { field1: '', field2: 'Coupon Rate %', field3: 'Early Redemption (any value)', showField2: true }
    case 'stock': case 'mutual_fund': case 'crypto': case 'digital_gold': case 'reit': case 'invit':
      return { field1: 'Additional Investment', field2: 'Target Price', field3: 'Sell Quantity', showField2: true }
    default:
      return { field1: 'Amount', field2: 'Rate %', field3: 'Lump Sum', showField2: true }
  }
}

const inrFmt = new Intl.NumberFormat('en-IN', { style: 'currency', currency: 'INR', maximumFractionDigits: 0 })

let nextId = 0
function makeId() {
  return `change-${++nextId}`
}

function emptyChange(): TimelineChange {
  return { id: makeId(), date: '', emi_amount: '', interest_rate: '', lump_sum: '' }
}

export function SimulationPanel({ instrumentType, instrumentSubType, instrumentId, onSimulationResult, onClose }: SimulationPanelProps) {
  const [changes, setChanges] = useState<TimelineChange[]>([emptyChange()])
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [result, setResult] = useState<SimulationResult | null>(null)

  const mountedRef = useRef(true)
  useEffect(() => {
    mountedRef.current = true
    return () => { mountedRef.current = false }
  }, [])

  function addChange() {
    setChanges((prev) => [...prev, emptyChange()])
  }

  function removeChange(id: string) {
    setChanges((prev) => prev.filter((c) => c.id !== id))
  }

  function updateChange(id: string, field: keyof TimelineChange, value: string) {
    setChanges((prev) => prev.map((c) => (c.id === id ? { ...c, [field]: value } : c)))
  }

  async function runSimulation() {
    setError(null)
    const timelineChanges = changes
      .filter((c) => c.date)
      .map((c) => {
        const entry: Record<string, unknown> = { date: c.date }
        if (c.emi_amount) entry.emi = parseFloat(c.emi_amount)
        if (c.interest_rate) entry.rate = parseFloat(c.interest_rate)
        if (c.lump_sum) entry.lump_sum = parseFloat(c.lump_sum)
        return entry
      })

    if (timelineChanges.length === 0) {
      setError('Add at least one change with a date.')
      return
    }

    setLoading(true)
    try {
      const api = instrumentType === 'liability' ? liabilitiesApi : investmentsApi
      const data = await api.simulate(instrumentId, timelineChanges)
      if (!mountedRef.current) return
      setResult(data as SimulationResult)
      onSimulationResult(data as SimulationResult)
    } catch (err: any) {
      if (!mountedRef.current) return
      const msg = err?.response?.data?.error || err?.response?.data?.detail || err?.message || 'Simulation failed'
      setError(msg)
    } finally {
      if (mountedRef.current) setLoading(false)
    }
  }

  const fieldCfg = getFieldConfig(instrumentType, instrumentSubType)
  const inputClass = "w-full rounded-md border border-gray-300 bg-white px-2.5 py-1.5 text-sm focus:border-purple-500 focus:ring-1 focus:ring-purple-500 outline-none"

  return (
    <div className="mx-6 my-4 space-y-4">
      {/* Timeline Changes Card */}
      <div className="rounded-lg border border-purple-200 bg-purple-50/30">
        <div className="flex items-center justify-between px-4 py-3 border-b border-purple-100">
          <h3 className="text-sm font-semibold text-purple-900">What-If Timeline Changes</h3>
          <button
            onClick={onClose}
            className="text-xs text-gray-500 hover:text-gray-700 transition-colors"
          >
            Cancel
          </button>
        </div>

        <div className="divide-y divide-purple-100">
          {changes.map((change) => (
            <div key={change.id} className="px-4 py-3 grid grid-cols-[1fr_1fr_1fr_1fr_auto] gap-3 items-end">
              {/* Date */}
              <div>
                <label className="block text-xs font-medium text-gray-600 mb-1">Date</label>
                <input
                  type="date"
                  value={change.date}
                  onChange={(e) => updateChange(change.id, 'date', e.target.value)}
                  className={inputClass}
                />
              </div>

              {/* Field 1: EMI / SIP / Contribution / etc */}
              {fieldCfg.field1 ? (
                <div>
                  <label className="block text-xs font-medium text-gray-600 mb-1">{fieldCfg.field1}</label>
                  <input
                    type="number"
                    placeholder="Optional"
                    value={change.emi_amount}
                    onChange={(e) => updateChange(change.id, 'emi_amount', e.target.value)}
                    className={inputClass}
                  />
                </div>
              ) : <div />}

              {/* Field 2: Interest Rate / Step-up / Target Price / etc */}
              {fieldCfg.showField2 && fieldCfg.field2 ? (
                <div>
                  <label className="block text-xs font-medium text-gray-600 mb-1">{fieldCfg.field2}</label>
                  <input
                    type="number"
                    step="0.01"
                    placeholder="Optional"
                    value={change.interest_rate}
                    onChange={(e) => updateChange(change.id, 'interest_rate', e.target.value)}
                    className={inputClass}
                  />
                </div>
              ) : <div />}

              {/* Field 3: Lump Sum / Sell Qty / etc */}
              {fieldCfg.field3 ? (
                <div>
                  <label className="block text-xs font-medium text-gray-600 mb-1">{fieldCfg.field3}</label>
                  <input
                    type="number"
                    placeholder="Optional"
                    value={change.lump_sum}
                    onChange={(e) => updateChange(change.id, 'lump_sum', e.target.value)}
                    className={inputClass}
                  />
                </div>
              ) : <div />}

              {/* Remove */}
              <button
                onClick={() => removeChange(change.id)}
                disabled={changes.length <= 1}
                className="rounded-md p-1.5 text-gray-400 hover:bg-red-50 hover:text-red-500 transition-colors disabled:opacity-30 disabled:cursor-not-allowed"
              >
                <svg className="h-4 w-4" fill="none" viewBox="0 0 24 24" strokeWidth={2} stroke="currentColor">
                  <path strokeLinecap="round" strokeLinejoin="round" d="M6 18L18 6M6 6l12 12" />
                </svg>
              </button>
            </div>
          ))}
        </div>

        {/* Actions */}
        <div className="flex items-center gap-3 px-4 py-3 border-t border-purple-100">
          <button
            onClick={addChange}
            className="text-sm font-medium text-purple-600 hover:text-purple-800 transition-colors"
          >
            + Add Change
          </button>
          <div className="flex-1" />
          <button
            onClick={runSimulation}
            disabled={loading}
            className="px-4 py-1.5 rounded-lg bg-blue-600 text-white text-sm font-medium hover:bg-blue-700 disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
          >
            {loading ? 'Running...' : 'Run Simulation'}
          </button>
        </div>
      </div>

      {/* Error */}
      {error && (
        <div className="rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">
          {error}
        </div>
      )}

      {/* Results */}
      {result?.comparison && (
        <div className="rounded-lg border border-gray-200 bg-white">
          <div className="px-4 py-3 border-b border-gray-100">
            <h3 className="text-sm font-semibold text-gray-900">Simulation Results</h3>
          </div>

          <div className="px-4 py-4">
            {/* Comparison Grid */}
            <div className="overflow-hidden rounded-lg border border-gray-200">
              <table className="w-full text-sm">
                <thead>
                  <tr className="bg-gray-50">
                    <th className="px-4 py-2.5 text-left text-xs font-semibold text-gray-500 uppercase tracking-wide">Metric</th>
                    <th className="px-4 py-2.5 text-right text-xs font-semibold text-gray-500 uppercase tracking-wide">Original</th>
                    <th className="px-4 py-2.5 text-right text-xs font-semibold text-gray-500 uppercase tracking-wide">Simulated</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-gray-100">
                  {instrumentType === 'liability' ? (
                    <>
                      <tr>
                        <td className="px-4 py-2.5 font-medium text-gray-700">Payoff Date</td>
                        <td className="px-4 py-2.5 text-right text-gray-600">
                          {result.comparison.original_payoff_date
                            ? new Date(result.comparison.original_payoff_date).toLocaleDateString('en-IN', { month: 'short', year: 'numeric' })
                            : 'N/A'}
                        </td>
                        <td className="px-4 py-2.5 text-right text-gray-600">
                          {result.comparison.simulated_payoff_date
                            ? new Date(result.comparison.simulated_payoff_date).toLocaleDateString('en-IN', { month: 'short', year: 'numeric' })
                            : 'N/A'}
                        </td>
                      </tr>
                      <tr>
                        <td className="px-4 py-2.5 font-medium text-gray-700">Total Interest</td>
                        <td className="px-4 py-2.5 text-right text-gray-600">{inrFmt.format(result.comparison.original_total_interest)}</td>
                        <td className="px-4 py-2.5 text-right text-gray-600">{inrFmt.format(result.comparison.simulated_total_interest)}</td>
                      </tr>
                      <tr>
                        <td className="px-4 py-2.5 font-medium text-gray-700">Duration (months)</td>
                        <td className="px-4 py-2.5 text-right text-gray-600">{result.comparison.original_months}</td>
                        <td className="px-4 py-2.5 text-right text-gray-600">{result.comparison.simulated_months}</td>
                      </tr>
                      <tr className="bg-green-50/60">
                        <td className="px-4 py-2.5 font-medium text-gray-700">Months Saved</td>
                        <td className="px-4 py-2.5" />
                        <td className={`px-4 py-2.5 text-right font-semibold ${result.comparison.months_saved > 0 ? 'text-green-600' : result.comparison.months_saved < 0 ? 'text-red-600' : 'text-gray-600'}`}>
                          {result.comparison.months_saved > 0 ? `${result.comparison.months_saved} months` : result.comparison.months_saved < 0 ? `${Math.abs(result.comparison.months_saved)} months more` : 'None'}
                        </td>
                      </tr>
                      <tr className="bg-green-50/60">
                        <td className="px-4 py-2.5 font-medium text-gray-700">Interest Saved</td>
                        <td className="px-4 py-2.5" />
                        <td className={`px-4 py-2.5 text-right font-semibold ${result.comparison.interest_saved > 0 ? 'text-green-600' : result.comparison.interest_saved < 0 ? 'text-red-600' : 'text-gray-600'}`}>
                          {inrFmt.format(result.comparison.interest_saved)}
                        </td>
                      </tr>
                    </>
                  ) : (
                    <>
                      <tr>
                        <td className="px-4 py-2.5 font-medium text-gray-700">Maturity Value</td>
                        <td className="px-4 py-2.5 text-right text-gray-600">{inrFmt.format(result.comparison.original_maturity_value ?? 0)}</td>
                        <td className="px-4 py-2.5 text-right text-gray-600">{inrFmt.format(result.comparison.simulated_maturity_value ?? 0)}</td>
                      </tr>
                      <tr>
                        <td className="px-4 py-2.5 font-medium text-gray-700">Total Invested</td>
                        <td className="px-4 py-2.5 text-right text-gray-600">{inrFmt.format(result.comparison.original_total_invested ?? 0)}</td>
                        <td className="px-4 py-2.5 text-right text-gray-600">{inrFmt.format(result.comparison.simulated_total_invested ?? 0)}</td>
                      </tr>
                      <tr>
                        <td className="px-4 py-2.5 font-medium text-gray-700">Duration (months)</td>
                        <td className="px-4 py-2.5 text-right text-gray-600">{result.comparison.original_months}</td>
                        <td className="px-4 py-2.5 text-right text-gray-600">{result.comparison.simulated_months}</td>
                      </tr>
                      <tr className="bg-green-50/60">
                        <td className="px-4 py-2.5 font-medium text-gray-700">Additional Corpus</td>
                        <td className="px-4 py-2.5" />
                        <td className={`px-4 py-2.5 text-right font-semibold ${(result.comparison.additional_corpus ?? 0) > 0 ? 'text-green-600' : (result.comparison.additional_corpus ?? 0) < 0 ? 'text-red-600' : 'text-gray-600'}`}>
                          {inrFmt.format(result.comparison.additional_corpus ?? 0)}
                        </td>
                      </tr>
                    </>
                  )}
                </tbody>
              </table>
            </div>

            {/* Apply Button */}
            <div className="mt-4 flex justify-end">
              <button
                disabled
                className="px-4 py-1.5 rounded-lg border border-purple-300 text-purple-600 text-sm font-medium opacity-50 cursor-not-allowed"
                title="Apply as Restructure (coming soon)"
              >
                Apply as Restructure
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
