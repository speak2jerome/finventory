import { useState } from 'react'
import { Button } from '@/components/ui/Button.tsx'
import { Input } from '@/components/ui/Input.tsx'
import { Select } from '@/components/ui/Select.tsx'
import { useAccounts } from '@/hooks/useAccounts.ts'
import { useCreateHolding } from '@/hooks/useInvestments.ts'
import MetadataFormFields from '@/components/form/MetadataFormFields.tsx'
import { investmentFieldDefs } from '@/schemas/metadata/fieldDefs.ts'
import { INVESTMENT_TYPE_LABELS } from '@/types/investment.ts'
import type { InvestmentType } from '@/types/investment.ts'

const investmentTypes = Object.entries(INVESTMENT_TYPE_LABELS).map(([value, label]) => ({
  value: value as InvestmentType,
  label,
}))

interface InvestmentFormProps {
  onSuccess: () => void
  onCancel: () => void
}

export function InvestmentForm({ onSuccess, onCancel }: InvestmentFormProps) {
  const { data: accountsData } = useAccounts({ page_size: 100 })
  const createMutation = useCreateHolding()

  const [form, setForm] = useState({
    name: '',
    investment_type: 'mutual_fund' as InvestmentType,
    account: '',
    provider: '',
    expected_return_rate: '',
    is_recurring: false,
    recurring_amount: '',
    recurring_day: '',
  })

  const [metadata, setMetadata] = useState<Record<string, unknown>>({})
  const [error, setError] = useState<string | null>(null)

  const handleChange = (e: React.ChangeEvent<HTMLInputElement | HTMLSelectElement>) => {
    const value = e.target.type === 'checkbox' ? (e.target as HTMLInputElement).checked : e.target.value

    if (e.target.name === 'investment_type') {
      setForm((prev) => ({ ...prev, [e.target.name]: value }))
      setMetadata({})
      return
    }

    setForm((prev) => ({ ...prev, [e.target.name]: value }))
  }

  const handleMetadataChange = (field: string, value: unknown) => {
    setMetadata((prev) => ({ ...prev, [field]: value }))
  }

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setError(null)
    try {
      await createMutation.mutateAsync({
        name: form.name,
        investment_type: form.investment_type,
        account: form.account,
        provider: form.provider || undefined,
        expected_return_rate: form.expected_return_rate || undefined,
        is_recurring: form.is_recurring,
        recurring_amount: form.is_recurring && form.recurring_amount ? form.recurring_amount : undefined,
        recurring_day: form.is_recurring && form.recurring_day ? parseInt(form.recurring_day) : undefined,
        metadata: Object.keys(metadata).length > 0 ? metadata : undefined,
      })
      onSuccess()
    } catch (err: any) {
      const msg = err?.response?.data?.detail
        || err?.response?.data?.error
        || (err?.response?.data && typeof err.response.data === 'object'
            ? Object.values(err.response.data).flat().join(' ')
            : null)
        || 'Failed to save. Please check your inputs and try again.'
      setError(typeof msg === 'string' ? msg : 'Validation error. Please check your inputs.')
    }
  }

  const accounts = accountsData?.results ?? []

  return (
    <form onSubmit={handleSubmit} className="space-y-4">
      <Input id="name" name="name" label="Instrument Name" value={form.name} onChange={handleChange} required placeholder="e.g. HDFC Mid-Cap Opportunities" />
      <Select id="investment_type" name="investment_type" label="Type" value={form.investment_type} onChange={handleChange} options={investmentTypes} />
      <Select id="account" name="account" label="Linked Account" value={form.account} onChange={handleChange} options={accounts.map((a) => ({ value: a.id, label: a.name }))} placeholder="Select account" />
      <Input id="provider" name="provider" label="Provider / AMC" value={form.provider} onChange={handleChange} placeholder="e.g. HDFC AMC, Zerodha" />
      <Input id="expected_return_rate" name="expected_return_rate" label="Expected Return Rate (%)" type="number" step="0.01" min="0" max="100" value={form.expected_return_rate} onChange={handleChange} />

      <label className="flex items-center gap-2 text-sm">
        <input type="checkbox" name="is_recurring" checked={form.is_recurring} onChange={handleChange} className="rounded border-gray-300" />
        This is a recurring investment (SIP)
      </label>

      {form.is_recurring && (
        <div className="grid grid-cols-2 gap-3">
          <Input id="recurring_amount" name="recurring_amount" label="SIP Amount" type="number" step="0.01" min="0.01" value={form.recurring_amount} onChange={handleChange} />
          <Input id="recurring_day" name="recurring_day" label="SIP Day (1-28)" type="number" min="1" max="28" value={form.recurring_day} onChange={handleChange} />
        </div>
      )}

      <MetadataFormFields
        schema={investmentFieldDefs[form.investment_type] ?? {}}
        values={metadata}
        onChange={handleMetadataChange}
      />

      {error && (
        <div className="rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">
          {error}
        </div>
      )}

      <div className="flex gap-3 pt-4">
        <Button type="submit" loading={createMutation.isPending} className="flex-1">Create Holding</Button>
        <Button type="button" variant="outline" onClick={onCancel}>Cancel</Button>
      </div>
    </form>
  )
}
