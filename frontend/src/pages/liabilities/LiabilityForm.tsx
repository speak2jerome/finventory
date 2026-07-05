import { useState } from 'react'
import { Button } from '@/components/ui/Button.tsx'
import { Input } from '@/components/ui/Input.tsx'
import { Select } from '@/components/ui/Select.tsx'
import { useAccounts } from '@/hooks/useAccounts.ts'
import { useCreateLiability } from '@/hooks/useLiabilities.ts'
import { LIABILITY_TYPE_LABELS } from '@/types/liability.ts'
import type { LiabilityType } from '@/types/liability.ts'
import MetadataFormFields from '@/components/form/MetadataFormFields.tsx'
import { liabilityFieldDefs } from '@/schemas/metadata/fieldDefs.ts'

const liabilityTypes = Object.entries(LIABILITY_TYPE_LABELS).map(([value, label]) => ({ value: value as LiabilityType, label }))

interface LiabilityFormProps {
  onSuccess: () => void
  onCancel: () => void
}

export function LiabilityForm({ onSuccess, onCancel }: LiabilityFormProps) {
  const { data: accountsData } = useAccounts({ page_size: 100 })
  const createMutation = useCreateLiability()

  const [form, setForm] = useState({
    name: '',
    liability_type: 'personal_loan' as LiabilityType,
    lender_name: '',
    original_amount: '',
    current_balance: '',
    interest_rate: '',
    tenure_months: '',
    emi_amount: '',
    start_date: new Date().toISOString().split('T')[0],
    end_date: '',
    payment_account: '',
  })

  const [metadata, setMetadata] = useState<Record<string, unknown>>({})
  const [error, setError] = useState<string | null>(null)

  const handleChange = (e: React.ChangeEvent<HTMLInputElement | HTMLSelectElement>) => {
    const { name, value } = e.target
    setForm((prev) => ({ ...prev, [name]: value }))
    if (name === 'liability_type') {
      setMetadata({})
    }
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
        liability_type: form.liability_type,
        lender_name: form.lender_name || undefined,
        original_amount: form.original_amount,
        current_balance: form.current_balance || undefined,
        interest_rate: form.interest_rate || undefined,
        tenure_months: form.tenure_months ? parseInt(form.tenure_months) : undefined,
        emi_amount: form.emi_amount || undefined,
        start_date: form.start_date,
        end_date: form.end_date || undefined,
        payment_account: form.payment_account || undefined,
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
      <Input id="name" name="name" label="Loan Name" value={form.name} onChange={handleChange} required placeholder="e.g. HDFC Home Loan" />
      <Select id="liability_type" name="liability_type" label="Type" value={form.liability_type} onChange={handleChange} options={liabilityTypes} />
      <Input id="lender_name" name="lender_name" label="Lender" value={form.lender_name} onChange={handleChange} placeholder="e.g. HDFC Bank" />
      <div className="grid grid-cols-2 gap-3">
        <Input id="original_amount" name="original_amount" label="Original Amount" type="number" step="0.01" min="0.01" value={form.original_amount} onChange={handleChange} required />
        <Input id="current_balance" name="current_balance" label="Current Balance" type="number" step="0.01" min="0" value={form.current_balance} onChange={handleChange} />
      </div>
      <div className="grid grid-cols-3 gap-3">
        <Input id="interest_rate" name="interest_rate" label="Interest Rate (%)" type="number" step="0.01" min="0" max="100" value={form.interest_rate} onChange={handleChange} />
        <Input id="tenure_months" name="tenure_months" label="Tenure (months)" type="number" min="1" value={form.tenure_months} onChange={handleChange} />
        <Input id="emi_amount" name="emi_amount" label="EMI Amount" type="number" step="0.01" min="0" value={form.emi_amount} onChange={handleChange} />
      </div>
      <div className="grid grid-cols-2 gap-3">
        <Input id="start_date" name="start_date" label="Start Date" type="date" value={form.start_date} onChange={handleChange} required />
        <Input id="end_date" name="end_date" label="End Date" type="date" value={form.end_date} onChange={handleChange} />
      </div>
      <Select id="payment_account" name="payment_account" label="Payment Account" value={form.payment_account} onChange={handleChange} options={accounts.map((a) => ({ value: a.id, label: a.name }))} placeholder="Optional" />
      <MetadataFormFields
        schema={liabilityFieldDefs[form.liability_type] ?? {}}
        values={metadata}
        onChange={handleMetadataChange}
      />
      {error && (
        <div className="rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">
          {error}
        </div>
      )}
      <div className="flex gap-3 pt-4">
        <Button type="submit" loading={createMutation.isPending} className="flex-1">Add Liability</Button>
        <Button type="button" variant="outline" onClick={onCancel}>Cancel</Button>
      </div>
    </form>
  )
}
