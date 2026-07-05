import { useState } from 'react'
import { Tabs, TabsList, TabsTrigger, TabsContent } from '@/components/ui/Tabs.tsx'
import { Card, CardHeader, CardTitle } from '@/components/ui/Card.tsx'
import { Button } from '@/components/ui/Button.tsx'
import { Input } from '@/components/ui/Input.tsx'
import { Select } from '@/components/ui/Select.tsx'
import { calculatorsApi } from '@/lib/api/endpoints/calculators.ts'
import apiClient from '@/lib/api/client.ts'

// ---------------------------------------------------------------------------
// Helpers
// ---------------------------------------------------------------------------

function fmt(n: number): string {
  return new Intl.NumberFormat('en-IN', {
    style: 'currency',
    currency: 'INR',
    maximumFractionDigits: 0,
  }).format(n)
}

function fmtPct(n: number): string {
  return `${n}%`
}

/** Alternating-row result table */
function ResultTable({ rows }: { rows: Array<{ label: string; value: string | number; bold?: boolean; colorClass?: string }> }) {
  return (
    <table className="mt-4 w-full text-sm">
      <thead>
        <tr className="border-b border-gray-200">
          <th className="py-2 text-left font-medium text-gray-600">Item</th>
          <th className="py-2 text-right font-medium text-gray-600">Amount</th>
        </tr>
      </thead>
      <tbody>
        {rows.map((row, idx) => (
          <tr
            key={idx}
            className={[
              idx % 2 === 0 ? 'bg-gray-50' : 'bg-white',
              row.bold ? 'border-t-2 border-gray-300 font-bold' : '',
            ].join(' ')}
          >
            <td className={`py-2 pl-3 text-left ${row.bold ? 'text-gray-900' : 'text-gray-700'}`}>{row.label}</td>
            <td className={`py-2 pr-3 text-right ${row.colorClass ?? (row.bold ? 'text-gray-900' : 'text-gray-800')}`}>
              {row.value}
            </td>
          </tr>
        ))}
      </tbody>
    </table>
  )
}

/** Sub-tab pill selector */
function SubTabSelector({
  tabs,
  activeTab,
  onChange,
}: {
  tabs: Array<{ key: string; label: string }>
  activeTab: string
  onChange: (key: string) => void
}) {
  return (
    <div className="mb-6 flex flex-wrap gap-2">
      {tabs.map((tab) => (
        <button
          key={tab.key}
          onClick={() => onChange(tab.key)}
          className={[
            'rounded-full px-4 py-1.5 text-sm font-medium transition-colors',
            activeTab === tab.key
              ? 'bg-primary-600 text-white shadow-sm'
              : 'bg-gray-100 text-gray-600 hover:bg-gray-200 hover:text-gray-900',
          ].join(' ')}
        >
          {tab.label}
        </button>
      ))}
    </div>
  )
}

function CalculatorCard({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <Card>
      <CardHeader>
        <CardTitle>{title}</CardTitle>
      </CardHeader>
      <div className="px-6 pb-6">{children}</div>
    </Card>
  )
}

/** Collapsible section */
function CollapsibleSection({ title, defaultOpen = false, children }: { title: string; defaultOpen?: boolean; children: React.ReactNode }) {
  const [open, setOpen] = useState(defaultOpen)
  return (
    <div className="mt-4 rounded-lg border border-gray-200">
      <button
        type="button"
        onClick={() => setOpen(!open)}
        className="flex w-full items-center justify-between px-4 py-3 text-left text-sm font-medium text-gray-700 hover:bg-gray-50"
      >
        {title}
        <span className="text-gray-400">{open ? '\u25B2' : '\u25BC'}</span>
      </button>
      {open && <div className="border-t border-gray-200 px-4 pb-4 pt-3">{children}</div>}
    </div>
  )
}

// ---------------------------------------------------------------------------
// FD Calculator
// ---------------------------------------------------------------------------

function FDCalculator() {
  const [form, setForm] = useState({
    deposit_amount: '100000',
    interest_rate: '7.5',
    tenure_months: '12',
    compounding_frequency: 'quarterly',
    is_cumulative: true,
  })
  const [result, setResult] = useState<Record<string, number> | null>(null)
  const [loading, setLoading] = useState(false)

  const calculate = async () => {
    setLoading(true)
    try {
      const res = await calculatorsApi.fdMaturity({
        deposit_amount: form.deposit_amount,
        interest_rate: form.interest_rate,
        tenure_months: Number(form.tenure_months),
        compounding_frequency: form.compounding_frequency,
        is_cumulative: form.is_cumulative,
      })
      setResult(res)
    } catch {
      setResult(null)
    } finally {
      setLoading(false)
    }
  }

  return (
    <CalculatorCard title="Fixed Deposit Calculator">
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        <Input
          label="Deposit Amount"
          type="number"
          value={form.deposit_amount}
          onChange={(e) => setForm({ ...form, deposit_amount: e.target.value })}
          placeholder="100000"
        />
        <Input
          label="Interest Rate (%)"
          type="number"
          step="0.01"
          value={form.interest_rate}
          onChange={(e) => setForm({ ...form, interest_rate: e.target.value })}
          placeholder="7.5"
        />
        <Input
          label="Tenure (months)"
          type="number"
          value={form.tenure_months}
          onChange={(e) => setForm({ ...form, tenure_months: e.target.value })}
          placeholder="12"
        />
        <Select
          label="Compounding"
          value={form.compounding_frequency}
          onChange={(e) => setForm({ ...form, compounding_frequency: e.target.value })}
          options={[
            { value: 'monthly', label: 'Monthly' },
            { value: 'quarterly', label: 'Quarterly' },
            { value: 'semi_annual', label: 'Semi-Annual' },
            { value: 'annual', label: 'Annual' },
          ]}
        />
      </div>
      <div className="mt-4 flex items-center gap-4">
        <label className="flex items-center gap-2 text-sm text-gray-700">
          <input
            type="checkbox"
            checked={form.is_cumulative}
            onChange={(e) => setForm({ ...form, is_cumulative: e.target.checked })}
            className="rounded border-gray-300"
          />
          Cumulative
        </label>
        <Button onClick={calculate} loading={loading} size="sm">
          Calculate
        </Button>
      </div>
      {result && Object.keys(result).length > 0 && (
        <ResultTable
          rows={[
            { label: 'Deposit Amount', value: fmt(Number(form.deposit_amount)) },
            { label: 'Maturity Amount', value: fmt(result.maturity_amount) },
            { label: 'Total Interest Earned', value: fmt(result.total_interest) },
            ...(result.periodic_interest != null
              ? [{ label: 'Periodic Interest Payout', value: fmt(result.periodic_interest) }]
              : []),
          ]}
        />
      )}
    </CalculatorCard>
  )
}

// ---------------------------------------------------------------------------
// SIP Calculator
// ---------------------------------------------------------------------------

function SIPCalculator() {
  const [form, setForm] = useState({
    sip_amount: '5000',
    total_installments: '120',
    completed_installments: '0',
    step_up_pct: '0',
  })
  const [result, setResult] = useState<Record<string, number> | null>(null)
  const [loading, setLoading] = useState(false)

  const calculate = async () => {
    setLoading(true)
    try {
      const res = await calculatorsApi.sipProjection({
        sip_amount: form.sip_amount,
        total_installments: Number(form.total_installments),
        completed_installments: Number(form.completed_installments),
        step_up_pct: form.step_up_pct,
      })
      setResult(res)
    } catch {
      setResult(null)
    } finally {
      setLoading(false)
    }
  }

  return (
    <CalculatorCard title="SIP Projection Calculator">
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        <Input
          label="Monthly SIP Amount"
          type="number"
          value={form.sip_amount}
          onChange={(e) => setForm({ ...form, sip_amount: e.target.value })}
          placeholder="5000"
        />
        <Input
          label="Total Installments"
          type="number"
          value={form.total_installments}
          onChange={(e) => setForm({ ...form, total_installments: e.target.value })}
          placeholder="120"
        />
        <Input
          label="Completed Installments"
          type="number"
          value={form.completed_installments}
          onChange={(e) => setForm({ ...form, completed_installments: e.target.value })}
          placeholder="0"
        />
        <Input
          label="Annual Step-up (%)"
          type="number"
          step="0.01"
          value={form.step_up_pct}
          onChange={(e) => setForm({ ...form, step_up_pct: e.target.value })}
          placeholder="0"
        />
      </div>
      <div className="mt-4">
        <Button onClick={calculate} loading={loading} size="sm">
          Calculate
        </Button>
      </div>
      {result && Object.keys(result).length > 0 && (
        <ResultTable
          rows={[
            { label: 'Total Investment', value: fmt(result.total_investment) },
            { label: 'Projected Corpus', value: fmt(result.projected_corpus) },
            { label: 'Wealth Gain', value: fmt(result.projected_corpus - result.total_investment) },
            { label: 'Remaining Installments', value: String(result.remaining_installments) },
          ]}
        />
      )}
    </CalculatorCard>
  )
}

// ---------------------------------------------------------------------------
// RD Calculator
// ---------------------------------------------------------------------------

function RDCalculator() {
  const [form, setForm] = useState({
    monthly_deposit: '5000',
    interest_rate: '7',
    tenure_months: '24',
  })
  const [result, setResult] = useState<Record<string, number> | null>(null)
  const [loading, setLoading] = useState(false)

  const calculate = async () => {
    setLoading(true)
    try {
      const res = await calculatorsApi.rdMaturity({
        monthly_deposit: form.monthly_deposit,
        interest_rate: form.interest_rate,
        tenure_months: Number(form.tenure_months),
      })
      setResult(res)
    } catch {
      setResult(null)
    } finally {
      setLoading(false)
    }
  }

  return (
    <CalculatorCard title="Recurring Deposit Calculator">
      <div className="grid gap-4 sm:grid-cols-3">
        <Input
          label="Monthly Deposit"
          type="number"
          value={form.monthly_deposit}
          onChange={(e) => setForm({ ...form, monthly_deposit: e.target.value })}
          placeholder="5000"
        />
        <Input
          label="Interest Rate (%)"
          type="number"
          step="0.01"
          value={form.interest_rate}
          onChange={(e) => setForm({ ...form, interest_rate: e.target.value })}
          placeholder="7"
        />
        <Input
          label="Tenure (months)"
          type="number"
          value={form.tenure_months}
          onChange={(e) => setForm({ ...form, tenure_months: e.target.value })}
          placeholder="24"
        />
      </div>
      <div className="mt-4">
        <Button onClick={calculate} loading={loading} size="sm">
          Calculate
        </Button>
      </div>
      {result && Object.keys(result).length > 0 && (
        <ResultTable
          rows={[
            { label: 'Total Invested', value: fmt(result.total_invested) },
            { label: 'Total Interest Earned', value: fmt(result.total_interest) },
            { label: 'Maturity Amount', value: fmt(result.maturity_amount), bold: true },
          ]}
        />
      )}
    </CalculatorCard>
  )
}

// ---------------------------------------------------------------------------
// PPF Calculator
// ---------------------------------------------------------------------------

function PPFCalculator() {
  const [form, setForm] = useState({
    annual_contribution: '150000',
    current_balance: '0',
    interest_rate: '7.1',
    year_of_opening: '2020',
    extension_blocks: '0',
  })
  const [result, setResult] = useState<Record<string, number> | null>(null)
  const [loading, setLoading] = useState(false)

  const calculate = async () => {
    setLoading(true)
    try {
      const res = await calculatorsApi.ppfProjection({
        annual_contribution: form.annual_contribution,
        current_balance: form.current_balance,
        interest_rate: form.interest_rate,
        year_of_opening: form.year_of_opening ? Number(form.year_of_opening) : undefined,
        extension_blocks: Number(form.extension_blocks),
      })
      setResult(res)
    } catch {
      setResult(null)
    } finally {
      setLoading(false)
    }
  }

  return (
    <CalculatorCard title="PPF Projection Calculator">
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        <Input
          label="Annual Contribution"
          type="number"
          value={form.annual_contribution}
          onChange={(e) => setForm({ ...form, annual_contribution: e.target.value })}
          placeholder="150000"
        />
        <Input
          label="Current Balance"
          type="number"
          value={form.current_balance}
          onChange={(e) => setForm({ ...form, current_balance: e.target.value })}
          placeholder="0"
        />
        <Input
          label="Interest Rate (%)"
          type="number"
          step="0.01"
          value={form.interest_rate}
          onChange={(e) => setForm({ ...form, interest_rate: e.target.value })}
          placeholder="7.1"
        />
        <Input
          label="Year of Opening"
          type="number"
          value={form.year_of_opening}
          onChange={(e) => setForm({ ...form, year_of_opening: e.target.value })}
          placeholder="2020"
        />
        <Input
          label="Extension Blocks (5-yr each)"
          type="number"
          value={form.extension_blocks}
          onChange={(e) => setForm({ ...form, extension_blocks: e.target.value })}
          placeholder="0"
        />
      </div>
      <div className="mt-4">
        <Button onClick={calculate} loading={loading} size="sm">
          Calculate
        </Button>
      </div>
      {result && Object.keys(result).length > 0 && (
        <ResultTable
          rows={[
            { label: 'Current Balance', value: fmt(result.current_balance) },
            ...(result.projected_maturity != null
              ? [{ label: 'Projected Maturity', value: fmt(result.projected_maturity), bold: true as const }]
              : []),
            ...(result.years_remaining != null
              ? [{ label: 'Years Remaining', value: String(result.years_remaining) }]
              : []),
            ...(result.maturity_year != null
              ? [{ label: 'Maturity Year', value: String(result.maturity_year) }]
              : []),
          ]}
        />
      )}
    </CalculatorCard>
  )
}

// ---------------------------------------------------------------------------
// Bond YTM Calculator
// ---------------------------------------------------------------------------

function BondYTMCalculator() {
  const [form, setForm] = useState({
    face_value: '1000',
    coupon_rate: '8',
    purchase_price: '950',
    maturity_date: '',
    units: '1',
    coupon_frequency: 'semi_annual',
  })
  const [result, setResult] = useState<Record<string, number> | null>(null)
  const [loading, setLoading] = useState(false)

  const calculate = async () => {
    setLoading(true)
    try {
      const res = await calculatorsApi.bondYtm({
        face_value: form.face_value,
        coupon_rate: form.coupon_rate,
        purchase_price: form.purchase_price,
        maturity_date: form.maturity_date,
        units: Number(form.units),
        coupon_frequency: form.coupon_frequency,
      })
      setResult(res)
    } catch {
      setResult(null)
    } finally {
      setLoading(false)
    }
  }

  return (
    <CalculatorCard title="Bond YTM Calculator">
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        <Input
          label="Face Value"
          type="number"
          value={form.face_value}
          onChange={(e) => setForm({ ...form, face_value: e.target.value })}
          placeholder="1000"
        />
        <Input
          label="Coupon Rate (%)"
          type="number"
          step="0.01"
          value={form.coupon_rate}
          onChange={(e) => setForm({ ...form, coupon_rate: e.target.value })}
          placeholder="8"
        />
        <Input
          label="Purchase Price"
          type="number"
          value={form.purchase_price}
          onChange={(e) => setForm({ ...form, purchase_price: e.target.value })}
          placeholder="950"
        />
        <Input
          label="Maturity Date"
          type="date"
          value={form.maturity_date}
          onChange={(e) => setForm({ ...form, maturity_date: e.target.value })}
        />
        <Input
          label="Units"
          type="number"
          value={form.units}
          onChange={(e) => setForm({ ...form, units: e.target.value })}
          placeholder="1"
        />
        <Select
          label="Coupon Frequency"
          value={form.coupon_frequency}
          onChange={(e) => setForm({ ...form, coupon_frequency: e.target.value })}
          options={[
            { value: 'monthly', label: 'Monthly' },
            { value: 'quarterly', label: 'Quarterly' },
            { value: 'semi_annual', label: 'Semi-Annual' },
            { value: 'annual', label: 'Annual' },
          ]}
        />
      </div>
      <div className="mt-4">
        <Button onClick={calculate} loading={loading} size="sm">
          Calculate
        </Button>
      </div>
      {result && Object.keys(result).length > 0 && (
        <ResultTable
          rows={[
            { label: 'Approx. YTM', value: fmtPct(result.ytm_approx_pct), bold: true },
            { label: 'Annual Coupon', value: fmt(result.annual_coupon) },
            { label: 'Coupon Payment', value: fmt(result.coupon_payment) },
            { label: 'Years to Maturity', value: String(result.years_to_maturity) },
            { label: 'Total Periods', value: String(result.total_periods) },
          ]}
        />
      )}
    </CalculatorCard>
  )
}

// ---------------------------------------------------------------------------
// EMI / Amortization Calculator
// ---------------------------------------------------------------------------

function EMICalculator() {
  const [form, setForm] = useState({
    principal: '5000000',
    annual_rate: '8.5',
    tenure_months: '240',
  })
  const [result, setResult] = useState<Record<string, unknown> | null>(null)
  const [loading, setLoading] = useState(false)

  const calculate = async () => {
    setLoading(true)
    try {
      const res = await calculatorsApi.amortization({
        principal: form.principal,
        annual_rate: form.annual_rate,
        tenure_months: Number(form.tenure_months),
      })
      setResult(res)
    } catch {
      setResult(null)
    } finally {
      setLoading(false)
    }
  }

  return (
    <CalculatorCard title="EMI / Amortization Calculator">
      <div className="grid gap-4 sm:grid-cols-3">
        <Input
          label="Loan Amount"
          type="number"
          value={form.principal}
          onChange={(e) => setForm({ ...form, principal: e.target.value })}
          placeholder="5000000"
        />
        <Input
          label="Interest Rate (%)"
          type="number"
          step="0.01"
          value={form.annual_rate}
          onChange={(e) => setForm({ ...form, annual_rate: e.target.value })}
          placeholder="8.5"
        />
        <Input
          label="Tenure (months)"
          type="number"
          value={form.tenure_months}
          onChange={(e) => setForm({ ...form, tenure_months: e.target.value })}
          placeholder="240"
        />
      </div>
      <div className="mt-4">
        <Button onClick={calculate} loading={loading} size="sm">
          Calculate
        </Button>
      </div>
      {result && Object.keys(result).length > 0 && (
        <div className="mt-4 space-y-4">
          <ResultTable
            rows={[
              { label: 'Loan Amount', value: fmt(Number(form.principal)) },
              { label: 'Monthly EMI', value: fmt(result.emi as number), bold: true },
              { label: 'Total Interest', value: fmt(result.total_interest as number) },
              { label: 'Total Payment', value: fmt(result.total_payment as number), bold: true },
            ]}
          />
          {Array.isArray(result.schedule) && (result.schedule as Array<Record<string, number>>).length > 0 && (
            <div>
              <h4 className="mb-2 text-sm font-medium text-gray-700">Amortization Schedule (first 24 months)</h4>
              <div className="max-h-72 overflow-auto rounded-lg border border-gray-200">
                <table className="w-full text-left text-xs">
                  <thead className="sticky top-0 bg-gray-100">
                    <tr>
                      <th className="px-3 py-2">Month</th>
                      <th className="px-3 py-2 text-right">EMI</th>
                      <th className="px-3 py-2 text-right">Principal</th>
                      <th className="px-3 py-2 text-right">Interest</th>
                      <th className="px-3 py-2 text-right">Balance</th>
                    </tr>
                  </thead>
                  <tbody>
                    {(result.schedule as Array<Record<string, number>>).map((row, idx) => (
                      <tr key={row.month} className={idx % 2 === 0 ? 'bg-gray-50' : 'bg-white'}>
                        <td className="px-3 py-1.5">{row.month}</td>
                        <td className="px-3 py-1.5 text-right">{fmt(row.emi)}</td>
                        <td className="px-3 py-1.5 text-right">{fmt(row.principal)}</td>
                        <td className="px-3 py-1.5 text-right">{fmt(row.interest)}</td>
                        <td className="px-3 py-1.5 text-right">{fmt(row.closing_balance)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}
        </div>
      )}
    </CalculatorCard>
  )
}

// ---------------------------------------------------------------------------
// Prepayment Impact Calculator
// ---------------------------------------------------------------------------

function PrepaymentCalculator() {
  const [form, setForm] = useState({
    current_balance: '4000000',
    annual_rate: '8.5',
    remaining_months: '180',
    emi: '43391',
    prepay_amount: '500000',
    strategy: 'reduce_tenure',
  })
  const [result, setResult] = useState<Record<string, number | string> | null>(null)
  const [loading, setLoading] = useState(false)

  const calculate = async () => {
    setLoading(true)
    try {
      const res = await calculatorsApi.prepaymentImpact({
        current_balance: form.current_balance,
        annual_rate: form.annual_rate,
        remaining_months: Number(form.remaining_months),
        emi: form.emi,
        prepay_amount: form.prepay_amount,
        strategy: form.strategy,
      })
      setResult(res)
    } catch {
      setResult(null)
    } finally {
      setLoading(false)
    }
  }

  return (
    <CalculatorCard title="Prepayment Impact Calculator">
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        <Input
          label="Current Balance"
          type="number"
          value={form.current_balance}
          onChange={(e) => setForm({ ...form, current_balance: e.target.value })}
          placeholder="3000000"
        />
        <Input
          label="Interest Rate (%)"
          type="number"
          step="0.01"
          value={form.annual_rate}
          onChange={(e) => setForm({ ...form, annual_rate: e.target.value })}
          placeholder="8.5"
        />
        <Input
          label="Remaining Months"
          type="number"
          value={form.remaining_months}
          onChange={(e) => setForm({ ...form, remaining_months: e.target.value })}
          placeholder="180"
        />
        <Input
          label="Current EMI"
          type="number"
          value={form.emi}
          onChange={(e) => setForm({ ...form, emi: e.target.value })}
          placeholder="30000"
        />
        <Input
          label="Prepayment Amount"
          type="number"
          value={form.prepay_amount}
          onChange={(e) => setForm({ ...form, prepay_amount: e.target.value })}
          placeholder="500000"
        />
        <Select
          label="Strategy"
          value={form.strategy}
          onChange={(e) => setForm({ ...form, strategy: e.target.value })}
          options={[
            { value: 'reduce_tenure', label: 'Reduce Tenure' },
            { value: 'reduce_emi', label: 'Reduce EMI' },
          ]}
        />
      </div>
      <div className="mt-4">
        <Button onClick={calculate} loading={loading} size="sm">
          Calculate
        </Button>
      </div>
      {result && Object.keys(result).length > 0 && (
        <ResultTable
          rows={[
            { label: 'New Balance', value: fmt(result.new_balance as number) },
            ...(result.months_saved != null
              ? [{ label: 'Months Saved', value: String(result.months_saved) }]
              : []),
            ...(result.interest_saved != null
              ? [{ label: 'Interest Saved', value: fmt(result.interest_saved as number), bold: true as const }]
              : []),
            ...(result.new_emi != null
              ? [{ label: 'New EMI', value: fmt(result.new_emi as number) }]
              : []),
            ...(result.emi_reduction != null
              ? [{ label: 'EMI Reduction', value: fmt(result.emi_reduction as number) }]
              : []),
            ...(result.new_tenure_months != null
              ? [{ label: 'New Tenure (months)', value: String(result.new_tenure_months) }]
              : []),
          ]}
        />
      )}
    </CalculatorCard>
  )
}

// ---------------------------------------------------------------------------
// Credit Card Payoff Calculator
// ---------------------------------------------------------------------------

function CCPayoffCalculator() {
  const [form, setForm] = useState({
    balance: '85000',
    monthly_rate_pct: '3.5',
    min_payment_pct: '5',
  })
  const [result, setResult] = useState<Record<string, number | string | null> | null>(null)
  const [loading, setLoading] = useState(false)

  const calculate = async () => {
    setLoading(true)
    try {
      const res = await calculatorsApi.ccPayoff({
        balance: form.balance,
        monthly_rate_pct: form.monthly_rate_pct,
        min_payment_pct: form.min_payment_pct,
      })
      setResult(res)
    } catch {
      setResult(null)
    } finally {
      setLoading(false)
    }
  }

  return (
    <CalculatorCard title="Credit Card Payoff Calculator">
      <div className="grid gap-4 sm:grid-cols-3">
        <Input
          label="Outstanding Balance"
          type="number"
          value={form.balance}
          onChange={(e) => setForm({ ...form, balance: e.target.value })}
          placeholder="100000"
        />
        <Input
          label="Monthly Interest Rate (%)"
          type="number"
          step="0.01"
          value={form.monthly_rate_pct}
          onChange={(e) => setForm({ ...form, monthly_rate_pct: e.target.value })}
          placeholder="3.5"
        />
        <Input
          label="Min Payment (%)"
          type="number"
          step="0.01"
          value={form.min_payment_pct}
          onChange={(e) => setForm({ ...form, min_payment_pct: e.target.value })}
          placeholder="5"
        />
      </div>
      <div className="mt-4">
        <Button onClick={calculate} loading={loading} size="sm">
          Calculate
        </Button>
      </div>
      {result && Object.keys(result).length > 0 && (
        <div className="mt-4">
          {result.warning && (
            <p className="mb-2 text-sm font-medium text-danger-600">{result.warning as string}</p>
          )}
          <ResultTable
            rows={[
              ...(result.months_at_minimum != null
                ? [{ label: 'Months to Pay Off', value: String(result.months_at_minimum) }]
                : []),
              ...(result.total_at_minimum != null
                ? [{ label: 'Total Amount Paid', value: fmt(result.total_at_minimum as number), bold: true as const }]
                : []),
              ...(result.total_interest_at_minimum != null
                ? [{ label: 'Total Interest Paid', value: fmt(result.total_interest_at_minimum as number) }]
                : []),
            ]}
          />
        </div>
      )}
    </CalculatorCard>
  )
}

// ---------------------------------------------------------------------------
// Retirement Calculator
// ---------------------------------------------------------------------------

function RetirementCalculator() {
  const [form, setForm] = useState({
    current_age: '30',
    target_age: '60',
    desired_monthly_income: '100000',
    expected_inflation: '6',
    expected_return_pre: '12',
    expected_return_post: '8',
    life_expectancy: '85',
    existing_retirement_corpus: '0',
  })
  const [result, setResult] = useState<Record<string, number> | null>(null)
  const [loading, setLoading] = useState(false)

  const calculate = async () => {
    setLoading(true)
    try {
      const res = await calculatorsApi.retirementCorpus({
        current_age: Number(form.current_age),
        target_age: Number(form.target_age),
        desired_monthly_income: form.desired_monthly_income,
        expected_inflation: form.expected_inflation,
        expected_return_pre: form.expected_return_pre,
        expected_return_post: form.expected_return_post,
        life_expectancy: Number(form.life_expectancy),
        existing_retirement_corpus: form.existing_retirement_corpus,
      })
      setResult(res)
    } catch {
      setResult(null)
    } finally {
      setLoading(false)
    }
  }

  return (
    <CalculatorCard title="Retirement Corpus Calculator">
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        <Input
          label="Current Age"
          type="number"
          value={form.current_age}
          onChange={(e) => setForm({ ...form, current_age: e.target.value })}
          placeholder="30"
        />
        <Input
          label="Retirement Age"
          type="number"
          value={form.target_age}
          onChange={(e) => setForm({ ...form, target_age: e.target.value })}
          placeholder="60"
        />
        <Input
          label="Desired Monthly Income (today)"
          type="number"
          value={form.desired_monthly_income}
          onChange={(e) => setForm({ ...form, desired_monthly_income: e.target.value })}
          placeholder="50000"
        />
        <Input
          label="Expected Inflation (%)"
          type="number"
          step="0.01"
          value={form.expected_inflation}
          onChange={(e) => setForm({ ...form, expected_inflation: e.target.value })}
        />
        <Input
          label="Pre-retirement Return (%)"
          type="number"
          step="0.01"
          value={form.expected_return_pre}
          onChange={(e) => setForm({ ...form, expected_return_pre: e.target.value })}
        />
        <Input
          label="Post-retirement Return (%)"
          type="number"
          step="0.01"
          value={form.expected_return_post}
          onChange={(e) => setForm({ ...form, expected_return_post: e.target.value })}
        />
        <Input
          label="Life Expectancy"
          type="number"
          value={form.life_expectancy}
          onChange={(e) => setForm({ ...form, life_expectancy: e.target.value })}
        />
        <Input
          label="Existing Corpus"
          type="number"
          value={form.existing_retirement_corpus}
          onChange={(e) => setForm({ ...form, existing_retirement_corpus: e.target.value })}
          placeholder="0"
        />
      </div>
      <div className="mt-4">
        <Button onClick={calculate} loading={loading} size="sm">
          Calculate
        </Button>
      </div>
      {result && Object.keys(result).length > 0 && (
        <ResultTable
          rows={[
            { label: 'Years to Retire', value: String(result.years_to_retire) },
            { label: 'Future Monthly Need', value: fmt(result.future_monthly_need) },
            { label: 'Corpus Needed at Retirement', value: fmt(result.corpus_needed), bold: true },
            { label: 'Existing Corpus at Retirement', value: fmt(result.existing_at_retirement) },
            { label: 'Gap to Bridge', value: fmt(result.gap) },
            { label: 'Monthly SIP Needed', value: fmt(result.monthly_sip_needed), bold: true },
          ]}
        />
      )}
    </CalculatorCard>
  )
}

// ---------------------------------------------------------------------------
// Future Cost Calculator
// ---------------------------------------------------------------------------

function FutureCostCalculator() {
  const [form, setForm] = useState({
    current_cost: '2000000',
    inflation_rate: '10',
    years: '10',
  })
  const [result, setResult] = useState<Record<string, number> | null>(null)
  const [loading, setLoading] = useState(false)

  const calculate = async () => {
    setLoading(true)
    try {
      const res = await calculatorsApi.futureCost({
        current_cost: form.current_cost,
        inflation_rate: form.inflation_rate,
        years: Number(form.years),
      })
      setResult(res)
    } catch {
      setResult(null)
    } finally {
      setLoading(false)
    }
  }

  return (
    <CalculatorCard title="Future Cost Calculator">
      <div className="grid gap-4 sm:grid-cols-3">
        <Input
          label="Current Cost"
          type="number"
          value={form.current_cost}
          onChange={(e) => setForm({ ...form, current_cost: e.target.value })}
          placeholder="1000000"
        />
        <Input
          label="Inflation Rate (%)"
          type="number"
          step="0.01"
          value={form.inflation_rate}
          onChange={(e) => setForm({ ...form, inflation_rate: e.target.value })}
          placeholder="8"
        />
        <Input
          label="Years"
          type="number"
          value={form.years}
          onChange={(e) => setForm({ ...form, years: e.target.value })}
          placeholder="10"
        />
      </div>
      <div className="mt-4">
        <Button onClick={calculate} loading={loading} size="sm">
          Calculate
        </Button>
      </div>
      {result && Object.keys(result).length > 0 && (
        <ResultTable
          rows={[
            { label: 'Current Cost', value: fmt(Number(form.current_cost)) },
            { label: 'Inflation Impact', value: fmt(result.inflation_impact) },
            { label: 'Future Cost', value: fmt(result.future_cost), bold: true },
          ]}
        />
      )}
    </CalculatorCard>
  )
}

// ---------------------------------------------------------------------------
// Monthly Savings Calculator
// ---------------------------------------------------------------------------

function MonthlySavingsCalculator() {
  const [form, setForm] = useState({
    target_amount: '1000000',
    current_savings: '0',
    months: '36',
    expected_annual_return: '0',
  })
  const [result, setResult] = useState<Record<string, number | boolean | string> | null>(null)
  const [loading, setLoading] = useState(false)

  const calculate = async () => {
    setLoading(true)
    try {
      const res = await calculatorsApi.monthlySavings({
        target_amount: form.target_amount,
        current_savings: form.current_savings,
        months: Number(form.months),
        expected_annual_return: form.expected_annual_return,
      })
      setResult(res)
    } catch {
      setResult(null)
    } finally {
      setLoading(false)
    }
  }

  return (
    <CalculatorCard title="Monthly Savings Calculator">
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        <Input
          label="Target Amount"
          type="number"
          value={form.target_amount}
          onChange={(e) => setForm({ ...form, target_amount: e.target.value })}
          placeholder="5000000"
        />
        <Input
          label="Current Savings"
          type="number"
          value={form.current_savings}
          onChange={(e) => setForm({ ...form, current_savings: e.target.value })}
          placeholder="0"
        />
        <Input
          label="Time Horizon (months)"
          type="number"
          value={form.months}
          onChange={(e) => setForm({ ...form, months: e.target.value })}
          placeholder="60"
        />
        <Input
          label="Expected Annual Return (%)"
          type="number"
          step="0.01"
          value={form.expected_annual_return}
          onChange={(e) => setForm({ ...form, expected_annual_return: e.target.value })}
          placeholder="10"
        />
      </div>
      <div className="mt-4">
        <Button onClick={calculate} loading={loading} size="sm">
          Calculate
        </Button>
      </div>
      {result && Object.keys(result).length > 0 && (
        <div className="mt-4">
          {result.already_achieved ? (
            <p className="rounded-lg bg-success-50 p-4 text-sm font-medium text-success-600">
              Target already achieved with your current savings!
            </p>
          ) : (
            <>
              <ResultTable
                rows={[
                  { label: 'Monthly Savings Needed', value: fmt(result.monthly_savings as number), bold: true },
                  { label: 'Total to Save', value: fmt(result.total_to_save as number) },
                  ...(result.months_remaining != null
                    ? [{ label: 'Months Remaining', value: String(result.months_remaining) }]
                    : []),
                ]}
              />
              {result.warning && (
                <p className="mt-2 text-sm text-danger-600">{result.warning as string}</p>
              )}
            </>
          )}
        </div>
      )}
    </CalculatorCard>
  )
}

// ---------------------------------------------------------------------------
// Enhanced Income Tax Calculator
// ---------------------------------------------------------------------------

interface TaxResult {
  gross_income: number
  standard_deduction: number
  total_deductions: number
  deduction_details: Record<string, number>
  taxable_income: number
  slab_tax: number
  rebate_87a: number
  tax_after_rebate: number
  surcharge: number
  cess: number
  total_tax: number
  effective_rate_pct: number
  regime: string
  financial_year: number
}

interface ComparisonResult {
  old_regime: TaxResult
  new_regime: TaxResult
  recommended: string
  savings: number
}

interface SalaryBreakdownResult {
  monthly_gross: number
  monthly_basic: number
  monthly_hra: number
  monthly_special: number
  monthly_pf_deduction: number
  monthly_professional_tax: number
  monthly_tax: number
  monthly_take_home: number
  annual_take_home: number
  hra_exemption: number
}

function effectiveRateColorClass(rate: number): string {
  if (rate < 15) return 'text-success-600'
  if (rate <= 25) return 'text-amber-600'
  return 'text-danger-600'
}

function TaxCalculator() {
  // Basic info
  const [form, setForm] = useState({
    gross_income: '1500000',
    regime: 'new',
    financial_year: '2025',
  })

  // Salary breakdown (optional)
  const [salary, setSalary] = useState({
    basic_salary: '',
    hra_received: '',
    special_allowance: '',
    pf_deduction: '',
    professional_tax: '',
    rent_paid: '',
    is_metro: true,
  })

  // Deductions (old regime)
  const [deductions, setDeductions] = useState({
    ded_80c: '150000',
    ded_80ccd_1b: '50000',
    ded_80d_self: '25000',
    ded_80d_parents: '0',
    ded_80e: '0',
    ded_24b: '0',
    ded_80tta: '0',
    ded_80g: '0',
  })

  const [result, setResult] = useState<TaxResult | null>(null)
  const [comparison, setComparison] = useState<ComparisonResult | null>(null)
  const [salaryResult, setSalaryResult] = useState<SalaryBreakdownResult | null>(null)
  const [loading, setLoading] = useState(false)
  const [compLoading, setCompLoading] = useState(false)

  const hasSalaryBreakdown =
    salary.basic_salary !== '' || salary.hra_received !== '' || salary.special_allowance !== ''

  const buildDeductions = () => {
    const deds: Record<string, string> = {}
    if (Number(deductions.ded_80c) > 0) deds['80c'] = deductions.ded_80c
    if (Number(deductions.ded_80ccd_1b) > 0) deds['80ccd_1b'] = deductions.ded_80ccd_1b
    const total80d = Number(deductions.ded_80d_self) + Number(deductions.ded_80d_parents)
    if (total80d > 0) deds['80d'] = String(total80d)
    if (Number(deductions.ded_80e) > 0) deds['80e'] = deductions.ded_80e
    if (Number(deductions.ded_24b) > 0) deds['24b'] = deductions.ded_24b
    if (Number(deductions.ded_80tta) > 0) deds['80tta'] = deductions.ded_80tta
    if (Number(deductions.ded_80g) > 0) deds['80g'] = deductions.ded_80g
    return deds
  }

  const calculate = async () => {
    setLoading(true)
    setComparison(null)
    setSalaryResult(null)
    try {
      const res = await calculatorsApi.incomeTax({
        gross_income: Number(form.gross_income),
        regime: form.regime,
        financial_year: Number(form.financial_year),
        deductions: form.regime === 'old' ? buildDeductions() : {},
      })
      setResult(res as TaxResult)

      // If salary breakdown provided, try to fetch take-home
      if (hasSalaryBreakdown) {
        try {
          const salaryRes = await apiClient
            .post('/tax/salary-breakdown/', {
              gross_income: Number(form.gross_income),
              regime: form.regime,
              financial_year: Number(form.financial_year),
              basic_salary: Number(salary.basic_salary) || 0,
              hra_received: Number(salary.hra_received) || 0,
              special_allowance: Number(salary.special_allowance) || 0,
              pf_deduction: Number(salary.pf_deduction) || 0,
              professional_tax: Number(salary.professional_tax) || 0,
              rent_paid: Number(salary.rent_paid) || 0,
              is_metro: salary.is_metro,
              deductions: form.regime === 'old' ? buildDeductions() : {},
            })
            .then((r) => r.data)
          setSalaryResult(salaryRes as SalaryBreakdownResult)
        } catch {
          // Salary breakdown endpoint may not exist yet, ignore
        }
      }
    } catch {
      setResult(null)
    } finally {
      setLoading(false)
    }
  }

  const compareRegimes = async () => {
    setCompLoading(true)
    try {
      const res = await calculatorsApi.regimeComparison({
        gross_income: Number(form.gross_income),
        financial_year: Number(form.financial_year),
        deductions: buildDeductions(),
      })
      setComparison(res as ComparisonResult)
    } catch {
      setComparison(null)
    } finally {
      setCompLoading(false)
    }
  }

  const renderTaxResultTable = (taxRes: TaxResult) => {
    const rows: Array<{ label: string; value: string; bold?: boolean; colorClass?: string }> = [
      { label: 'Gross Income', value: fmt(taxRes.gross_income) },
      { label: '(-) Standard Deduction', value: fmt(taxRes.standard_deduction) },
    ]

    // Show deduction details if present
    if (taxRes.deduction_details && Object.keys(taxRes.deduction_details).length > 0) {
      for (const [key, val] of Object.entries(taxRes.deduction_details)) {
        if (val > 0) {
          rows.push({ label: `(-) Section ${key.toUpperCase()}`, value: fmt(val) })
        }
      }
    } else if (taxRes.total_deductions > 0) {
      rows.push({ label: '(-) Total Deductions', value: fmt(taxRes.total_deductions) })
    }

    rows.push({ label: 'Taxable Income', value: fmt(taxRes.taxable_income), bold: true })
    rows.push({ label: 'Tax as per Slab', value: fmt(taxRes.slab_tax) })

    if (taxRes.rebate_87a > 0) {
      rows.push({ label: '(-) Rebate u/s 87A', value: fmt(taxRes.rebate_87a) })
    }

    rows.push({ label: 'Tax after Rebate', value: fmt(taxRes.tax_after_rebate) })

    if (taxRes.surcharge > 0) {
      rows.push({ label: '(+) Surcharge', value: fmt(taxRes.surcharge) })
    }

    rows.push({ label: '(+) Cess (4%)', value: fmt(taxRes.cess) })
    rows.push({ label: 'Total Tax', value: fmt(taxRes.total_tax), bold: true })
    rows.push({
      label: 'Effective Rate',
      value: fmtPct(taxRes.effective_rate_pct),
      bold: true,
      colorClass: effectiveRateColorClass(taxRes.effective_rate_pct),
    })

    return <ResultTable rows={rows} />
  }

  return (
    <div className="space-y-6">
      <CalculatorCard title="Income Tax Calculator">
        {/* Basic Info */}
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          <Input
            label="Gross Annual Income"
            type="number"
            value={form.gross_income}
            onChange={(e) => setForm({ ...form, gross_income: e.target.value })}
            placeholder="1500000"
          />
          <Select
            label="Financial Year"
            value={form.financial_year}
            onChange={(e) => setForm({ ...form, financial_year: e.target.value })}
            options={[
              { value: '2025', label: 'FY 2025-26' },
              { value: '2024', label: 'FY 2024-25' },
            ]}
          />
        </div>

        {/* Tax Regime Radio */}
        <div className="mt-4">
          <span className="mb-2 block text-sm font-medium text-gray-700">Tax Regime</span>
          <div className="flex gap-6">
            <label className="flex items-center gap-2 text-sm text-gray-700">
              <input
                type="radio"
                name="tax_regime"
                value="new"
                checked={form.regime === 'new'}
                onChange={() => setForm({ ...form, regime: 'new' })}
                className="text-primary-600"
              />
              New Regime
            </label>
            <label className="flex items-center gap-2 text-sm text-gray-700">
              <input
                type="radio"
                name="tax_regime"
                value="old"
                checked={form.regime === 'old'}
                onChange={() => setForm({ ...form, regime: 'old' })}
                className="text-primary-600"
              />
              Old Regime
            </label>
          </div>
        </div>

        {/* Salary Breakdown (collapsible, optional) */}
        <CollapsibleSection title="Salary Breakdown (Optional)">
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
            <Input
              label="Basic Salary (annual)"
              type="number"
              value={salary.basic_salary}
              onChange={(e) => setSalary({ ...salary, basic_salary: e.target.value })}
              placeholder="e.g. 600000"
            />
            <Input
              label="HRA Received (annual)"
              type="number"
              value={salary.hra_received}
              onChange={(e) => setSalary({ ...salary, hra_received: e.target.value })}
              placeholder="e.g. 300000"
            />
            <Input
              label="Special Allowance (annual)"
              type="number"
              value={salary.special_allowance}
              onChange={(e) => setSalary({ ...salary, special_allowance: e.target.value })}
              placeholder="e.g. 600000"
            />
            <Input
              label="PF Deduction (annual)"
              type="number"
              value={salary.pf_deduction}
              onChange={(e) => setSalary({ ...salary, pf_deduction: e.target.value })}
              placeholder="e.g. 72000"
            />
            <Input
              label="Professional Tax (annual)"
              type="number"
              value={salary.professional_tax}
              onChange={(e) => setSalary({ ...salary, professional_tax: e.target.value })}
              placeholder="e.g. 2500"
            />
            <Input
              label="Rent Paid (annual)"
              type="number"
              value={salary.rent_paid}
              onChange={(e) => setSalary({ ...salary, rent_paid: e.target.value })}
              placeholder="e.g. 240000"
            />
          </div>
          <div className="mt-3">
            <label className="flex items-center gap-2 text-sm text-gray-700">
              <input
                type="checkbox"
                checked={salary.is_metro}
                onChange={(e) => setSalary({ ...salary, is_metro: e.target.checked })}
                className="rounded border-gray-300"
              />
              Metro City (for HRA calculation)
            </label>
          </div>
        </CollapsibleSection>

        {/* Deductions Section (Old Regime only) */}
        {form.regime === 'old' && (
          <CollapsibleSection title="Deductions (Old Regime)" defaultOpen={true}>
            <div className="grid gap-4 sm:grid-cols-2">
              <div>
                <Input
                  label="Section 80C"
                  type="number"
                  value={deductions.ded_80c}
                  onChange={(e) => setDeductions({ ...deductions, ded_80c: e.target.value })}
                  placeholder="150000"
                />
                <p className="mt-1 text-xs text-gray-500">PPF, ELSS, LIC, EPF, etc. Max 1.5L</p>
              </div>
              <div>
                <Input
                  label="Section 80CCD(1B)"
                  type="number"
                  value={deductions.ded_80ccd_1b}
                  onChange={(e) => setDeductions({ ...deductions, ded_80ccd_1b: e.target.value })}
                  placeholder="50000"
                />
                <p className="mt-1 text-xs text-gray-500">NPS Additional. Max 50K</p>
              </div>
              <div>
                <Input
                  label="Section 80D - Self + Family"
                  type="number"
                  value={deductions.ded_80d_self}
                  onChange={(e) => setDeductions({ ...deductions, ded_80d_self: e.target.value })}
                  placeholder="25000"
                />
                <p className="mt-1 text-xs text-gray-500">Health Insurance. Max 25K (50K if senior)</p>
              </div>
              <div>
                <Input
                  label="Section 80D - Parents"
                  type="number"
                  value={deductions.ded_80d_parents}
                  onChange={(e) => setDeductions({ ...deductions, ded_80d_parents: e.target.value })}
                  placeholder="50000"
                />
                <p className="mt-1 text-xs text-gray-500">Parents Health Insurance. Max 50K</p>
              </div>
              <div>
                <Input
                  label="Section 80E"
                  type="number"
                  value={deductions.ded_80e}
                  onChange={(e) => setDeductions({ ...deductions, ded_80e: e.target.value })}
                  placeholder="0"
                />
                <p className="mt-1 text-xs text-gray-500">Education Loan Interest. No limit</p>
              </div>
              <div>
                <Input
                  label="Section 24(b)"
                  type="number"
                  value={deductions.ded_24b}
                  onChange={(e) => setDeductions({ ...deductions, ded_24b: e.target.value })}
                  placeholder="200000"
                />
                <p className="mt-1 text-xs text-gray-500">Home Loan Interest. Max 2L (self-occupied)</p>
              </div>
              <div>
                <Input
                  label="Section 80TTA"
                  type="number"
                  value={deductions.ded_80tta}
                  onChange={(e) => setDeductions({ ...deductions, ded_80tta: e.target.value })}
                  placeholder="10000"
                />
                <p className="mt-1 text-xs text-gray-500">Savings Account Interest. Max 10K</p>
              </div>
              <div>
                <Input
                  label="Section 80G"
                  type="number"
                  value={deductions.ded_80g}
                  onChange={(e) => setDeductions({ ...deductions, ded_80g: e.target.value })}
                  placeholder="0"
                />
                <p className="mt-1 text-xs text-gray-500">Donations</p>
              </div>
            </div>
          </CollapsibleSection>
        )}

        {/* Action buttons */}
        <div className="mt-6 flex gap-3">
          <Button onClick={calculate} loading={loading} size="sm">
            Calculate Tax
          </Button>
          <Button onClick={compareRegimes} loading={compLoading} size="sm" variant="secondary">
            Compare Both Regimes
          </Button>
        </div>

        {/* Tax Computation Result */}
        {result && (
          <div className="mt-6">
            <h4 className="mb-1 text-sm font-semibold text-gray-800">
              Tax Computation &mdash; {result.regime === 'new' ? 'New' : 'Old'} Regime &mdash; FY{' '}
              {result.financial_year}-{(result.financial_year % 100) + 1}
            </h4>
            {renderTaxResultTable(result)}
          </div>
        )}

        {/* Monthly Take-Home (salary breakdown) */}
        {salaryResult && (
          <div className="mt-6 rounded-lg border border-blue-200 bg-blue-50 p-4">
            <h4 className="mb-2 text-sm font-semibold text-blue-800">Monthly Take-Home Breakdown</h4>
            <ResultTable
              rows={[
                { label: 'Monthly Gross', value: fmt(salaryResult.monthly_gross) },
                { label: '(-) PF Deduction', value: fmt(salaryResult.monthly_pf_deduction) },
                { label: '(-) Professional Tax', value: fmt(salaryResult.monthly_professional_tax) },
                { label: '(-) Income Tax (monthly)', value: fmt(salaryResult.monthly_tax) },
                { label: 'Monthly Take-Home', value: fmt(salaryResult.monthly_take_home), bold: true },
                { label: 'Annual Take-Home', value: fmt(salaryResult.annual_take_home), bold: true },
                ...(salaryResult.hra_exemption > 0
                  ? [{ label: 'HRA Exemption (annual)', value: fmt(salaryResult.hra_exemption) }]
                  : []),
              ]}
            />
          </div>
        )}
      </CalculatorCard>

      {/* Regime Comparison */}
      {comparison && (
        <CalculatorCard title="Regime Comparison">
          <div className="grid gap-4 sm:grid-cols-2">
            <div
              className={`rounded-lg p-4 ${comparison.recommended === 'new' ? 'bg-success-50 ring-2 ring-success-300' : 'bg-gray-50'}`}
            >
              <h4 className="mb-2 text-sm font-semibold text-gray-800">
                New Regime {comparison.recommended === 'new' && '(Recommended)'}
              </h4>
              <ResultTable
                rows={[
                  { label: 'Taxable Income', value: fmt(comparison.new_regime.taxable_income) },
                  { label: 'Total Tax', value: fmt(comparison.new_regime.total_tax), bold: true },
                  {
                    label: 'Effective Rate',
                    value: fmtPct(comparison.new_regime.effective_rate_pct),
                    colorClass: effectiveRateColorClass(comparison.new_regime.effective_rate_pct),
                  },
                ]}
              />
            </div>
            <div
              className={`rounded-lg p-4 ${comparison.recommended === 'old' ? 'bg-success-50 ring-2 ring-success-300' : 'bg-gray-50'}`}
            >
              <h4 className="mb-2 text-sm font-semibold text-gray-800">
                Old Regime {comparison.recommended === 'old' && '(Recommended)'}
              </h4>
              <ResultTable
                rows={[
                  { label: 'Taxable Income', value: fmt(comparison.old_regime.taxable_income) },
                  { label: 'Total Tax', value: fmt(comparison.old_regime.total_tax), bold: true },
                  {
                    label: 'Effective Rate',
                    value: fmtPct(comparison.old_regime.effective_rate_pct),
                    colorClass: effectiveRateColorClass(comparison.old_regime.effective_rate_pct),
                  },
                ]}
              />
            </div>
          </div>
          <div className="mt-4 rounded-lg bg-primary-50 p-3 text-center">
            <span className="text-sm font-medium text-primary-800">
              You save {fmt(comparison.savings)} with the{' '}
              {comparison.recommended === 'new' ? 'New' : 'Old'} Regime
            </span>
          </div>
        </CalculatorCard>
      )}
    </div>
  )
}

// ---------------------------------------------------------------------------
// Sub-tab definitions
// ---------------------------------------------------------------------------

const INVESTMENT_TABS = [
  { key: 'fd', label: 'FD Calculator' },
  { key: 'sip', label: 'SIP Projection' },
  { key: 'rd', label: 'RD Maturity' },
  { key: 'ppf', label: 'PPF Projection' },
  { key: 'bond', label: 'Bond YTM' },
]

const LOAN_TABS = [
  { key: 'emi', label: 'EMI / Amortization' },
  { key: 'prepayment', label: 'Prepayment Impact' },
  { key: 'cc', label: 'Credit Card Payoff' },
]

const GOAL_TABS = [
  { key: 'retirement', label: 'Retirement Corpus' },
  { key: 'future_cost', label: 'Future Cost' },
  { key: 'monthly_savings', label: 'Monthly Savings' },
]

const TAX_TABS = [{ key: 'income_tax', label: 'Income Tax Calculator' }]

// ---------------------------------------------------------------------------
// Tab Content with sub-tab routing
// ---------------------------------------------------------------------------

function InvestmentsTab() {
  const [subTab, setSubTab] = useState('fd')
  return (
    <>
      <SubTabSelector tabs={INVESTMENT_TABS} activeTab={subTab} onChange={setSubTab} />
      {subTab === 'fd' && <FDCalculator />}
      {subTab === 'sip' && <SIPCalculator />}
      {subTab === 'rd' && <RDCalculator />}
      {subTab === 'ppf' && <PPFCalculator />}
      {subTab === 'bond' && <BondYTMCalculator />}
    </>
  )
}

function LoansTab() {
  const [subTab, setSubTab] = useState('emi')
  return (
    <>
      <SubTabSelector tabs={LOAN_TABS} activeTab={subTab} onChange={setSubTab} />
      {subTab === 'emi' && <EMICalculator />}
      {subTab === 'prepayment' && <PrepaymentCalculator />}
      {subTab === 'cc' && <CCPayoffCalculator />}
    </>
  )
}

function GoalsTab() {
  const [subTab, setSubTab] = useState('retirement')
  return (
    <>
      <SubTabSelector tabs={GOAL_TABS} activeTab={subTab} onChange={setSubTab} />
      {subTab === 'retirement' && <RetirementCalculator />}
      {subTab === 'future_cost' && <FutureCostCalculator />}
      {subTab === 'monthly_savings' && <MonthlySavingsCalculator />}
    </>
  )
}

function TaxTab() {
  const [subTab, setSubTab] = useState('income_tax')
  return (
    <>
      <SubTabSelector tabs={TAX_TABS} activeTab={subTab} onChange={setSubTab} />
      {subTab === 'income_tax' && <TaxCalculator />}
    </>
  )
}

// ---------------------------------------------------------------------------
// Main Page
// ---------------------------------------------------------------------------

export function CalculatorsPage() {
  return (
    <div className="page-container">
      <div className="page-header">
        <h1 className="page-title">Calculators</h1>
        <p className="page-description">
          Financial calculators to help you plan investments, loans, and goals.
        </p>
      </div>

      <Tabs defaultValue="investments">
        <TabsList>
          <TabsTrigger value="investments">Investments</TabsTrigger>
          <TabsTrigger value="loans">Loans</TabsTrigger>
          <TabsTrigger value="goals">Goals</TabsTrigger>
          <TabsTrigger value="tax">Tax</TabsTrigger>
        </TabsList>

        <TabsContent value="investments">
          <InvestmentsTab />
        </TabsContent>

        <TabsContent value="loans">
          <LoansTab />
        </TabsContent>

        <TabsContent value="goals">
          <GoalsTab />
        </TabsContent>

        <TabsContent value="tax">
          <TaxTab />
        </TabsContent>
      </Tabs>
    </div>
  )
}
