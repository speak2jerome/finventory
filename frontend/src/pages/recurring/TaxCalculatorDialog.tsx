import { useState, useEffect, useRef } from 'react'
import { SlideOver } from '@/components/ui/SlideOver.tsx'
import { Button } from '@/components/ui/Button.tsx'
import { Input } from '@/components/ui/Input.tsx'
import { Select } from '@/components/ui/Select.tsx'
import { Badge } from '@/components/ui/Badge.tsx'
import { useAccounts } from '@/hooks/useAccounts.ts'
import { useTaxIntegration } from '@/hooks/useRecurring.ts'
import { calculatorsApi } from '@/lib/api/endpoints/calculators.ts'
import { safeParseFloat, safeParseInt } from '@/lib/formatters.ts'
import type { RecurringRule, TaxIntegrationResponse } from '@/types/recurring.ts'
import { RECURRING_CATEGORY_LABELS } from '@/types/recurring.ts'

const fmt = (n: number) => new Intl.NumberFormat('en-IN', { style: 'currency', currency: 'INR', maximumFractionDigits: 0 }).format(n)

interface TaxCalculatorDialogProps {
  open: boolean
  onOpenChange: (open: boolean) => void
  rule: RecurringRule
  onComplete: () => void
}

const INCOME_TYPE_MAP: Record<string, string> = {
  salary: 'salary', pension: 'pension', freelance: 'freelance',
  business_income: 'business_income', rental_income: 'rental_income',
  dividend_income: 'dividend_income', interest_income: 'interest_income',
  capital_gains: 'capital_gains',
}

export function TaxCalculatorDialog({ open, onOpenChange, rule, onComplete }: TaxCalculatorDialogProps) {
  const [step, setStep] = useState(1)
  const [regime, setRegime] = useState<'new' | 'old'>('new')
  const [fy, setFy] = useState(2025)
  const [strategy, setStrategy] = useState<'monthly' | 'quarterly' | 'annual'>('monthly')
  const [account, setAccount] = useState(rule.account || '')
  const [autoPost, setAutoPost] = useState(false)

  // Deductions state (old regime only)
  const [deductions, setDeductions] = useState({
    '80c': 150000, '80ccd_1b': 50000, '80d': 25000,
    '80e': 0, '24b': 0, '80tta': 0, '80g': 0,
  })

  // Tax result
  const [taxResult, setTaxResult] = useState<Record<string, unknown> | null>(null)
  const [comparison, setComparison] = useState<{ new_regime: Record<string, unknown>; old_regime: Record<string, unknown>; recommended: string; savings: number } | null>(null)
  const [loading, setLoading] = useState(false)
  const [result, setResult] = useState<TaxIntegrationResponse | null>(null)
  const [error, setError] = useState<string | null>(null)

  const { data: accountsData } = useAccounts({ page_size: 100 })
  const taxMutation = useTaxIntegration()

  const accounts = accountsData?.results ?? []
  const incomeType = INCOME_TYPE_MAP[rule.recurring_category] || 'salary'
  const annualIncome = safeParseFloat(rule.amount) * 12

  const mountedRef = useRef(true)
  useEffect(() => {
    mountedRef.current = true
    return () => { mountedRef.current = false }
  }, [])

  useEffect(() => {
    if (accounts.length > 0 && !account) {
      setAccount(rule.account || accounts[0].id)
    }
  }, [accounts, rule.account, account])

  const calculateTax = async () => {
    setLoading(true)
    try {
      const data = await calculatorsApi.incomeTax({
        gross_income: annualIncome,
        regime,
        financial_year: fy,
        deductions: regime === 'old' ? deductions : {},
      })
      if (!mountedRef.current) return
      // Add TDS and remaining tax from rule metadata
      const annualTds = safeParseFloat(rule.metadata?.tds_amount) * 12
      const totalTax = (data as Record<string, unknown>).total_tax as number || 0
      const enriched = {
        ...data as Record<string, unknown>,
        tds_already_paid: annualTds,
        remaining_tax: Math.max(0, totalTax - annualTds),
        monthly_tax: Math.max(0, (totalTax - annualTds) / 12),
        quarterly_tax: Math.max(0, (totalTax - annualTds) / 4),
      }
      setTaxResult(enriched)
    } catch { /* handled */ }
    if (mountedRef.current) setLoading(false)
  }

  const compareRegimes = async () => {
    setLoading(true)
    try {
      const data = await calculatorsApi.regimeComparison({
        gross_income: annualIncome,
        financial_year: fy,
        deductions,
      })
      if (!mountedRef.current) return
      setComparison(data as { new_regime: Record<string, unknown>; old_regime: Record<string, unknown>; recommended: string; savings: number })
    } catch { /* handled */ }
    if (mountedRef.current) setLoading(false)
  }

  const handleCreateTaxPlan = async () => {
    setLoading(true)
    setError(null)
    try {
      const res = await taxMutation.mutateAsync({
        income_rule_id: rule.id,
        income_type: incomeType,
        regime,
        financial_year: fy,
        deductions: regime === 'old' ? deductions : {},
        tax_strategy: strategy,
        account: account || rule.account,
        auto_post: autoPost,
      })
      if (!mountedRef.current) return
      setResult(res as TaxIntegrationResponse)
      setStep(4)
    } catch (err: any) {
      if (!mountedRef.current) return
      const msg = err?.response?.data?.detail || err?.response?.data?.error || err?.message || 'Tax integration failed'
      if (import.meta.env.DEV) console.error('Tax integration error:', msg, err?.response?.data)
      setError(typeof msg === 'string' ? msg : JSON.stringify(msg))
    }
    if (mountedRef.current) setLoading(false)
  }

  const stepTitle = ['', 'Income Details', 'Regime & Deductions', 'Tax Result & Strategy', 'Confirmation'][step]

  return (
    <SlideOver open={open} onOpenChange={onOpenChange} title={`Tax Planning \u2014 Step ${step}/4`} description={stepTitle}>
      <div className="space-y-6">
        {/* Step indicator */}
        <div className="flex gap-1">
          {[1, 2, 3, 4].map(s => (
            <div key={s} className={`h-1.5 flex-1 rounded-full transition-colors ${s <= step ? 'bg-primary-500' : 'bg-gray-200'}`} />
          ))}
        </div>

        {/* Error banner */}
        {error && (
          <div role="alert" className="rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">
            {error}
          </div>
        )}

        {/* Step 1: Income Details */}
        {step === 1 && (
          <div className="space-y-4">
            <div className="rounded-lg border border-primary-100 bg-primary-50 p-4">
              <div className="flex justify-between items-center">
                <div>
                  <p className="text-sm font-medium text-gray-900">{rule.name}</p>
                  <p className="text-xs text-gray-500">{RECURRING_CATEGORY_LABELS[rule.recurring_category]} — {rule.frequency}</p>
                </div>
                <div className="text-right">
                  <p className="text-lg font-bold text-gray-900">{fmt(safeParseFloat(rule.amount))}<span className="text-sm font-normal text-gray-500">/mo</span></p>
                  <p className="text-xs text-gray-500">{fmt(annualIncome)}/year</p>
                </div>
              </div>
            </div>

            <div className="grid grid-cols-2 gap-3">
              <Select id="fy" label="Financial Year" value={String(fy)} onChange={(e) => setFy(safeParseInt(e.target.value, 2025))}
                options={[{ value: '2025', label: 'FY 2025-26' }, { value: '2024', label: 'FY 2024-25' }]} />
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Income Type</label>
                <Badge variant="info" className="text-sm">{RECURRING_CATEGORY_LABELS[rule.recurring_category]}</Badge>
              </div>
            </div>

            {/* Type-specific info */}
            {incomeType === 'freelance' && Boolean(rule.metadata?.presumptive_44ada) && (
              <div className="rounded-lg bg-amber-50 border border-amber-200 p-3 text-sm text-amber-800">
                Presumptive taxation (Sec 44ADA) applies. Only 50% of gross income ({fmt(annualIncome * 0.5)}) will be taxable.
              </div>
            )}
            {incomeType === 'business_income' && Boolean(rule.metadata?.presumptive_44ad) && (
              <div className="rounded-lg bg-amber-50 border border-amber-200 p-3 text-sm text-amber-800">
                Presumptive taxation (Sec 44AD) applies. {rule.metadata.digital_receipts ? '6%' : '8%'} of turnover ({fmt(annualIncome * (rule.metadata.digital_receipts ? 0.06 : 0.08) as number)}) will be taxable.
              </div>
            )}
            {incomeType === 'rental_income' && (
              <div className="rounded-lg bg-blue-50 border border-blue-200 p-3 text-sm text-blue-800">
                30% standard deduction on Net Annual Value applies automatically.
                {rule.metadata?.home_loan_interest ? ` Sec 24(b) interest deduction: ${fmt(rule.metadata.home_loan_interest as number)}` : ''}
              </div>
            )}
            {incomeType === 'capital_gains' && (
              <div className="rounded-lg bg-purple-50 border border-purple-200 p-3 text-sm text-purple-800">
                Capital gains are taxed at special rates. {rule.metadata?.asset_type === 'crypto' ? 'Crypto: flat 30%' : 'Rate depends on asset type and holding period.'}
              </div>
            )}

            <Button onClick={() => setStep(2)} className="w-full justify-center">
              Next: Regime & Deductions
            </Button>
          </div>
        )}

        {/* Step 2: Regime & Deductions */}
        {step === 2 && (
          <div className="space-y-4">
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">Tax Regime</label>
              <div className="flex gap-3">
                {(['new', 'old'] as const).map(r => (
                  <label key={r} className={`flex-1 flex items-center gap-2 rounded-lg border p-3 cursor-pointer transition-colors ${regime === r ? 'border-primary-500 bg-primary-50' : 'border-gray-200 hover:border-gray-300'}`}>
                    <input type="radio" value={r} checked={regime === r} onChange={() => setRegime(r)} className="h-4 w-4 text-primary-600" />
                    <div>
                      <p className="text-sm font-medium text-gray-900">{r === 'new' ? 'New Regime' : 'Old Regime'}</p>
                      <p className="text-xs text-gray-500">{r === 'new' ? 'Lower rates, no deductions' : 'Higher rates, all deductions'}</p>
                    </div>
                  </label>
                ))}
              </div>
            </div>

            <Button variant="outline" onClick={compareRegimes} loading={loading} className="w-full justify-center">
              Compare Both Regimes
            </Button>

            {comparison && (
              <div className="grid grid-cols-2 gap-3">
                {(['new_regime', 'old_regime'] as const).map(key => {
                  const r = comparison[key] as Record<string, unknown> | undefined
                  if (!r) return null
                  const isRecommended = comparison.recommended === (key === 'new_regime' ? 'new' : 'old')
                  return (
                    <div key={key} className={`rounded-lg border p-3 ${isRecommended ? 'border-green-500 ring-1 ring-green-500' : 'border-gray-200'}`}>
                      <div className="flex items-center gap-2 mb-2">
                        <p className="text-sm font-semibold">{key === 'new_regime' ? 'New' : 'Old'} Regime</p>
                        {isRecommended && <Badge variant="success">Recommended</Badge>}
                      </div>
                      <p className="text-lg font-bold text-gray-900">{fmt((r.total_tax as number) || 0)}</p>
                      <p className="text-xs text-gray-500">Effective: {((r.effective_rate_pct as number) || 0).toFixed(1)}%</p>
                    </div>
                  )
                })}
                {comparison.savings > 0 && (
                  <div className="col-span-2 rounded-lg bg-green-50 border border-green-200 p-3 text-sm text-green-800 text-center">
                    Save <strong>{fmt(comparison.savings)}</strong> with {comparison.recommended} regime
                  </div>
                )}
              </div>
            )}

            {regime === 'old' && (
              <div className="space-y-3 rounded-lg border border-gray-200 p-4">
                <h4 className="text-sm font-semibold text-gray-700">Deductions (Old Regime)</h4>
                <div className="grid grid-cols-2 gap-3">
                  <Input id="d80c" label="Section 80C" type="number" value={String(deductions['80c'])} onChange={e => setDeductions(p => ({...p, '80c': safeParseInt(e.target.value)}))} />
                  <Input id="d80ccd" label="80CCD(1B) NPS" type="number" value={String(deductions['80ccd_1b'])} onChange={e => setDeductions(p => ({...p, '80ccd_1b': safeParseInt(e.target.value)}))} />
                  <Input id="d80d" label="80D Health" type="number" value={String(deductions['80d'])} onChange={e => setDeductions(p => ({...p, '80d': safeParseInt(e.target.value)}))} />
                  <Input id="d80e" label="80E Education Loan" type="number" value={String(deductions['80e'])} onChange={e => setDeductions(p => ({...p, '80e': safeParseInt(e.target.value)}))} />
                  <Input id="d24b" label="24(b) Home Loan" type="number" value={String(deductions['24b'])} onChange={e => setDeductions(p => ({...p, '24b': safeParseInt(e.target.value)}))} />
                  <Input id="d80tta" label="80TTA Savings" type="number" value={String(deductions['80tta'])} onChange={e => setDeductions(p => ({...p, '80tta': safeParseInt(e.target.value)}))} />
                </div>
              </div>
            )}

            <div className="flex gap-3">
              <Button variant="outline" onClick={() => setStep(1)} className="flex-1 justify-center">Back</Button>
              <Button onClick={() => { calculateTax(); setStep(3); }} className="flex-1 justify-center">
                Next: Calculate Tax
              </Button>
            </div>
          </div>
        )}

        {/* Step 3: Result & Strategy */}
        {step === 3 && (
          <div className="space-y-4">
            {taxResult ? (
              <>
                {/* Tax breakdown */}
                <div className="rounded-lg border border-gray-200 overflow-hidden">
                  <table className="w-full text-sm">
                    <tbody>
                      {[
                        ['Gross Income', fmt(taxResult.gross_income as number)],
                        ['(-) Standard Deduction', fmt(taxResult.standard_deduction as number || 0)],
                        ...(taxResult.presumptive_income != null ? [['Presumptive Income', fmt(taxResult.presumptive_income as number)]] : []),
                        ...(taxResult.total_deductions && (taxResult.total_deductions as number) > 0 ? [['(-) Total Deductions', fmt(taxResult.total_deductions as number)]] : []),
                        ['Taxable Income', fmt(taxResult.taxable_income as number)],
                        ['Tax as per Slab', fmt(taxResult.slab_tax as number || 0)],
                        ...(taxResult.rebate_87a && (taxResult.rebate_87a as number) > 0 ? [['(-) Rebate u/s 87A', fmt(taxResult.rebate_87a as number)]] : []),
                        ...(taxResult.surcharge && (taxResult.surcharge as number) > 0 ? [['(+) Surcharge', fmt(taxResult.surcharge as number)]] : []),
                        ['(+) Cess (4%)', fmt(taxResult.cess as number || 0)],
                      ].map(([label, value], i) => (
                        <tr key={i} className={i % 2 === 0 ? 'bg-gray-50' : ''}>
                          <td className="px-4 py-2 text-gray-700">{label}</td>
                          <td className="px-4 py-2 text-right font-medium">{value}</td>
                        </tr>
                      ))}
                      <tr className="border-t-2 border-gray-300 bg-gray-100">
                        <td className="px-4 py-2 font-bold text-gray-900">Total Tax</td>
                        <td className="px-4 py-2 text-right font-bold text-gray-900">{fmt(taxResult.total_tax as number)}</td>
                      </tr>
                      <tr>
                        <td className="px-4 py-2 text-gray-700">Effective Rate</td>
                        <td className="px-4 py-2 text-right font-medium text-primary-600">{(taxResult.effective_rate_pct as number)?.toFixed(2)}%</td>
                      </tr>
                    </tbody>
                  </table>
                </div>

                {/* TDS + Remaining */}
                <div className="grid grid-cols-3 gap-3">
                  <div className="rounded-lg border p-3 text-center">
                    <p className="text-xs text-gray-500">Total Tax</p>
                    <p className="text-lg font-bold text-red-600">{fmt(taxResult.total_tax as number)}</p>
                  </div>
                  <div className="rounded-lg border p-3 text-center">
                    <p className="text-xs text-gray-500">TDS Paid</p>
                    <p className="text-lg font-bold text-green-600">{fmt(taxResult.tds_already_paid as number || 0)}</p>
                  </div>
                  <div className="rounded-lg border border-amber-200 bg-amber-50 p-3 text-center">
                    <p className="text-xs text-amber-600">Remaining</p>
                    <p className="text-lg font-bold text-amber-700">{fmt(taxResult.remaining_tax as number || 0)}</p>
                  </div>
                </div>

                {/* Tax Payment Strategy */}
                {(taxResult.remaining_tax as number) > 0 && (
                  <div className="space-y-3">
                    <h4 className="text-sm font-semibold text-gray-700">Tax Payment Strategy</h4>
                    <div className="space-y-2">
                      {([
                        { value: 'monthly' as const, label: 'Monthly', desc: `${fmt((taxResult.monthly_tax as number) || 0)}/month`, recommended: true },
                        { value: 'quarterly' as const, label: 'Quarterly (Advance Tax)', desc: `${fmt((taxResult.quarterly_tax as number) || 0)}/quarter` },
                        { value: 'annual' as const, label: 'Annual (at filing)', desc: `${fmt(taxResult.remaining_tax as number)} at once`, note: 'Interest u/s 234C may apply' },
                      ]).map(opt => (
                        <label key={opt.value} className={`flex items-center justify-between gap-3 rounded-lg border p-3 cursor-pointer transition-colors ${strategy === opt.value ? 'border-primary-500 bg-primary-50' : 'border-gray-200'}`}>
                          <div className="flex items-center gap-3">
                            <input type="radio" value={opt.value} checked={strategy === opt.value} onChange={() => setStrategy(opt.value)} className="h-4 w-4 text-primary-600" />
                            <div>
                              <span className="text-sm font-medium text-gray-900">{opt.label}</span>
                              {opt.recommended && <Badge variant="success" className="ml-2 text-xs">Recommended</Badge>}
                              {opt.note && <p className="text-xs text-amber-600">{opt.note}</p>}
                            </div>
                          </div>
                          <span className="text-sm font-medium text-gray-700">{opt.desc}</span>
                        </label>
                      ))}
                    </div>

                    <Select id="tax-account" label="Payment Account" value={account}
                      onChange={e => setAccount(e.target.value)}
                      options={accounts.map(a => ({ value: a.id, label: a.name }))}
                      placeholder="Select account" />

                    <label className="flex items-center gap-2 text-sm">
                      <input type="checkbox" checked={autoPost} onChange={e => setAutoPost(e.target.checked)} className="rounded border-gray-300" />
                      Auto-post tax payments (skip approval)
                    </label>
                  </div>
                )}
              </>
            ) : (
              <div className="flex justify-center py-8">
                <div className="h-8 w-8 animate-spin rounded-full border-4 border-primary-500 border-t-transparent" />
              </div>
            )}

            <div className="flex gap-3">
              <Button variant="outline" onClick={() => setStep(2)} className="flex-1 justify-center">Back</Button>
              <Button onClick={handleCreateTaxPlan} loading={loading} className="flex-1 justify-center" disabled={!taxResult}>
                {(taxResult?.remaining_tax as number) > 0 ? 'Create Tax Payment Plan' : 'Save Tax Info'}
              </Button>
            </div>
          </div>
        )}

        {/* Step 4: Confirmation */}
        {step === 4 && result && (
          <div className="space-y-4">
            <div className="rounded-lg bg-green-50 border border-green-200 p-4 text-center">
              <div className="text-3xl mb-2">{'\u2713'}</div>
              <h3 className="text-lg font-semibold text-green-800">Tax Plan Created</h3>
              <p className="text-sm text-green-600 mt-1">Your tax planning is set up successfully.</p>
            </div>

            <div className="space-y-3">
              <div className="rounded-lg border border-gray-200 p-3">
                <p className="text-xs text-gray-500">Income Rule Updated</p>
                <p className="text-sm font-medium text-gray-900">{rule.name}</p>
                <p className="text-xs text-gray-500 mt-1">Tax info saved to metadata</p>
              </div>

              {result.tax_payment_rule && (
                <div className="rounded-lg border border-primary-200 bg-primary-50 p-3">
                  <p className="text-xs text-primary-600">Tax Payment Rule Created</p>
                  <p className="text-sm font-medium text-gray-900">{result.tax_payment_rule.name}</p>
                  <p className="text-xs text-gray-500 mt-1">
                    {fmt(safeParseFloat(result.tax_payment_rule.amount))} / {result.tax_payment_rule.frequency}
                    {' '}starting {result.schedule.first_payment_date}
                  </p>
                </div>
              )}

              {result.schedule.note && (
                <div className="rounded-lg bg-amber-50 border border-amber-200 p-3 text-sm text-amber-800">
                  {result.schedule.note}
                </div>
              )}
            </div>

            <Button onClick={() => { onComplete(); onOpenChange(false); }} className="w-full justify-center">
              Done
            </Button>
          </div>
        )}
      </div>
    </SlideOver>
  )
}
