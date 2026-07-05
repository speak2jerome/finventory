import { useState } from 'react'
import { Button } from '@/components/ui/Button.tsx'
import { Input } from '@/components/ui/Input.tsx'
import { Select } from '@/components/ui/Select.tsx'
import { useAccounts } from '@/hooks/useAccounts.ts'
import { useCategories } from '@/hooks/useCategories.ts'
import { useCreateTransaction, useUpdateTransaction } from '@/hooks/useTransactions.ts'
import type { Transaction, TransactionType } from '@/types/transaction.ts'

const transactionTypes: { value: TransactionType; label: string }[] = [
  { value: 'income', label: 'Income' },
  { value: 'expense', label: 'Expense' },
  { value: 'transfer', label: 'Transfer' },
]

interface TransactionFormProps {
  transaction?: Transaction | null
  onSuccess: () => void
  onCancel: () => void
}

export function TransactionForm({ transaction, onSuccess, onCancel }: TransactionFormProps) {
  const isEdit = !!transaction
  const { data: accountsData } = useAccounts({ page_size: 100 })
  const { data: categoriesData } = useCategories()
  const createMutation = useCreateTransaction()
  const updateMutation = useUpdateTransaction()

  const [form, setForm] = useState({
    transaction_type: (transaction?.transaction_type ?? 'expense') as TransactionType,
    amount: transaction?.amount ?? '',
    date: transaction?.date ?? new Date().toISOString().split('T')[0],
    description: transaction?.description ?? '',
    notes: transaction?.notes ?? '',
    account_id: transaction?.account ?? '',
    to_account_id: transaction?.to_account ?? '',
    category_id: transaction?.category ?? '',
  })
  const [error, setError] = useState<string | null>(null)

  const handleChange = (e: React.ChangeEvent<HTMLInputElement | HTMLSelectElement>) => {
    setForm((prev) => ({ ...prev, [e.target.name]: e.target.value }))
  }

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setError(null)
    try {
      if (isEdit && transaction) {
        await updateMutation.mutateAsync({
          id: transaction.id,
          data: {
            description: form.description,
            notes: form.notes,
            category_id: form.category_id || undefined,
            date: form.date,
          } as any,
        })
      } else {
        await createMutation.mutateAsync({
          transaction_type: form.transaction_type,
          amount: form.amount,
          date: form.date,
          description: form.description,
          notes: form.notes || undefined,
          account_id: form.account_id,
          to_account_id: form.transaction_type === 'transfer' ? form.to_account_id : undefined,
          category_id: form.category_id || undefined,
        } as any)
      }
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
  const categories = categoriesData?.results ?? []

  const isPending = createMutation.isPending || updateMutation.isPending

  return (
    <form onSubmit={handleSubmit} className="space-y-4">
      <Select
        id="transaction_type"
        name="transaction_type"
        label="Type"
        value={form.transaction_type}
        onChange={handleChange}
        options={transactionTypes}
        disabled={isEdit}
      />

      <Input
        id="amount"
        name="amount"
        label="Amount"
        type="number"
        step="0.01"
        min="0.01"
        value={form.amount}
        onChange={handleChange}
        required
        disabled={isEdit}
      />

      <Input
        id="date"
        name="date"
        label="Date"
        type="date"
        value={form.date}
        onChange={handleChange}
        required
      />

      <Input
        id="description"
        name="description"
        label="Description"
        value={form.description}
        onChange={handleChange}
        required
      />

      <Select
        id="account_id"
        name="account_id"
        label="Account"
        value={form.account_id}
        onChange={handleChange}
        options={accounts.map((a) => ({ value: a.id, label: a.name }))}
        placeholder="Select account"
        disabled={isEdit}
      />

      {form.transaction_type === 'transfer' && (
        <Select
          id="to_account_id"
          name="to_account_id"
          label="To Account"
          value={form.to_account_id}
          onChange={handleChange}
          options={accounts.filter((a) => a.id !== form.account_id).map((a) => ({ value: a.id, label: a.name }))}
          placeholder="Select destination"
          disabled={isEdit}
        />
      )}

      <Select
        id="category_id"
        name="category_id"
        label="Category"
        value={form.category_id}
        onChange={handleChange}
        options={categories.map((c) => ({ value: c.id, label: c.name }))}
        placeholder="Select category (optional)"
      />

      <Input
        id="notes"
        name="notes"
        label="Notes"
        value={form.notes}
        onChange={handleChange}
      />

      {error && (
        <div className="rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">
          {error}
        </div>
      )}

      <div className="flex gap-3 pt-4">
        <Button type="submit" loading={isPending} className="flex-1">
          {isEdit ? 'Update' : 'Create'} Transaction
        </Button>
        <Button type="button" variant="outline" onClick={onCancel}>
          Cancel
        </Button>
      </div>
    </form>
  )
}
