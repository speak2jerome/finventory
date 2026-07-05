import { useState } from 'react'
import { Button } from '@/components/ui/Button.tsx'
import { Input } from '@/components/ui/Input.tsx'
import { Select } from '@/components/ui/Select.tsx'
import { useAccounts } from '@/hooks/useAccounts.ts'
import { useCategories } from '@/hooks/useCategories.ts'
import { useCreateRecurringRule } from '@/hooks/useRecurring.ts'
import { useInvestmentHoldings } from '@/hooks/useInvestments.ts'
import { useLiabilities } from '@/hooks/useLiabilities.ts'
import type { TransactionType } from '@/types/transaction.ts'
import type { RecurrenceFrequency } from '@/types/recurring.ts'
import { RECURRING_CATEGORY_LABELS } from '@/types/recurring.ts'
import type { RecurringCategory, RecurringRule } from '@/types/recurring.ts'
import MetadataFormFields from '@/components/form/MetadataFormFields.tsx'
import { recurringFieldDefs } from '@/schemas/metadata/fieldDefs.ts'

const transactionTypes = [
  { value: 'income', label: 'Income' },
  { value: 'expense', label: 'Expense' },
]

const frequencies = [
  { value: 'daily', label: 'Daily' },
  { value: 'weekly', label: 'Weekly' },
  { value: 'biweekly', label: 'Bi-weekly' },
  { value: 'monthly', label: 'Monthly' },
  { value: 'quarterly', label: 'Quarterly' },
  { value: 'semi_annual', label: 'Semi-annual' },
  { value: 'annual', label: 'Annual' },
]

const recurringCategories = Object.entries(RECURRING_CATEGORY_LABELS).map(([value, label]) => ({ value: value as RecurringCategory, label }))

interface RecurringFormProps {
  onSuccess: (rule?: RecurringRule) => void
  onCancel: () => void
}

export function RecurringForm({ onSuccess, onCancel }: RecurringFormProps) {
  const { data: accountsData } = useAccounts({ page_size: 100 })
  const { data: categoriesData } = useCategories()
  const { data: investmentsData } = useInvestmentHoldings({ page_size: 100, is_active: true })
  const { data: liabilitiesData } = useLiabilities({ page_size: 100, is_active: true })
  const createMutation = useCreateRecurringRule()

  const [form, setForm] = useState({
    name: '',
    transaction_type: 'expense' as TransactionType,
    amount: '',
    account: '',
    category: '',
    frequency: 'monthly' as RecurrenceFrequency,
    recurring_category: 'other' as RecurringCategory,
    start_date: new Date().toISOString().split('T')[0],
    end_date: '',
    description: '',
    auto_post: false,
    linked_investment: '',
    linked_liability: '',
  })

  const [metadata, setMetadata] = useState<Record<string, unknown>>({})
  const [error, setError] = useState<string | null>(null)

  const handleChange = (e: React.ChangeEvent<HTMLInputElement | HTMLSelectElement>) => {
    const value = e.target.type === 'checkbox' ? (e.target as HTMLInputElement).checked : e.target.value
    setForm((prev) => ({ ...prev, [e.target.name]: value }))
    if (e.target.name === 'recurring_category') {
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
      const result = await createMutation.mutateAsync({
        name: form.name,
        transaction_type: form.transaction_type,
        amount: form.amount,
        account: form.account,
        category: form.category || undefined,
        frequency: form.frequency,
        recurring_category: form.recurring_category,
        start_date: form.start_date,
        end_date: form.end_date || undefined,
        auto_post: form.auto_post,
        description: form.description || undefined,
        linked_investment: form.linked_investment || undefined,
        linked_liability: form.linked_liability || undefined,
        metadata: Object.keys(metadata).length > 0 ? metadata : undefined,
      })
      onSuccess(result as unknown as RecurringRule)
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
  const categories = categoriesData?.results ?? []
  const investments = investmentsData?.results ?? []
  const liabilities = liabilitiesData?.results ?? []

  return (
    <form onSubmit={handleSubmit} className="space-y-4">
      <Input id="name" name="name" label="Name" value={form.name} onChange={handleChange} required placeholder="e.g. Monthly Salary" />
      <div className="grid grid-cols-2 gap-3">
        <Select id="transaction_type" name="transaction_type" label="Type" value={form.transaction_type} onChange={handleChange} options={transactionTypes} />
        <Select id="frequency" name="frequency" label="Frequency" value={form.frequency} onChange={handleChange} options={frequencies} />
      </div>
      <Select id="recurring_category" name="recurring_category" label="Recurring Category" value={form.recurring_category} onChange={handleChange} options={recurringCategories} />
      <Input id="amount" name="amount" label="Amount" type="number" step="0.01" min="0.01" value={form.amount} onChange={handleChange} required />
      <Select id="account" name="account" label="Account" value={form.account} onChange={handleChange} options={accounts.map((a) => ({ value: a.id, label: a.name }))} placeholder="Select account" />
      <Select id="category" name="category" label="Category" value={form.category} onChange={handleChange} options={categories.map((c) => ({ value: c.id, label: c.name }))} placeholder="Optional" />
      <div className="grid grid-cols-2 gap-3">
        <Select id="linked_investment" name="linked_investment" label="Link to Investment" value={form.linked_investment} onChange={handleChange} options={investments.map((i) => ({ value: i.id, label: i.name }))} placeholder="None" />
        <Select id="linked_liability" name="linked_liability" label="Link to Liability" value={form.linked_liability} onChange={handleChange} options={liabilities.map((l) => ({ value: l.id, label: l.name }))} placeholder="None" />
      </div>
      <div className="grid grid-cols-2 gap-3">
        <Input id="start_date" name="start_date" label="Start Date" type="date" value={form.start_date} onChange={handleChange} required />
        <Input id="end_date" name="end_date" label="Valid Until" type="date" value={form.end_date} onChange={handleChange} />
      </div>
      <Input id="description" name="description" label="Description" value={form.description} onChange={handleChange} />
      <label className="flex items-center gap-2 text-sm">
        <input type="checkbox" name="auto_post" checked={form.auto_post} onChange={handleChange} className="rounded border-gray-300" />
        Auto-post (skip approval)
      </label>
      <MetadataFormFields
        schema={recurringFieldDefs[form.recurring_category] ?? {}}
        values={metadata}
        onChange={handleMetadataChange}
      />
      {error && (
        <div className="rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">
          {error}
        </div>
      )}
      <div className="flex gap-3 pt-4">
        <Button type="submit" loading={createMutation.isPending} className="flex-1">Create Rule</Button>
        <Button type="button" variant="outline" onClick={onCancel}>Cancel</Button>
      </div>
    </form>
  )
}
