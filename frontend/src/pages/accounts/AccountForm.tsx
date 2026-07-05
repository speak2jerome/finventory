import { useState } from 'react'
import { Button } from '@/components/ui/Button.tsx'
import { Input } from '@/components/ui/Input.tsx'
import { Select } from '@/components/ui/Select.tsx'
import { useCreateAccount, useUpdateAccount } from '@/hooks/useAccounts.ts'
import type { Account, AccountType } from '@/types/account.ts'

const accountTypes: { value: AccountType; label: string }[] = [
  { value: 'savings', label: 'Savings' },
  { value: 'checking', label: 'Checking' },
  { value: 'credit_card', label: 'Credit Card' },
  { value: 'cash', label: 'Cash' },
  { value: 'investment', label: 'Investment' },
  { value: 'loan', label: 'Loan' },
  { value: 'wallet', label: 'Digital Wallet' },
  { value: 'other', label: 'Other' },
]

interface AccountFormProps {
  account?: Account | null
  onSuccess: () => void
  onCancel: () => void
}

export function AccountForm({ account, onSuccess, onCancel }: AccountFormProps) {
  const isEdit = !!account
  const createMutation = useCreateAccount()
  const updateMutation = useUpdateAccount()

  const [form, setForm] = useState({
    name: account?.name ?? '',
    account_type: (account?.account_type ?? 'savings') as AccountType,
    initial_balance: account?.initial_balance ?? '0',
    institution_name: account?.institution_name ?? '',
    account_number_last4: account?.account_number_last4 ?? '',
  })
  const [error, setError] = useState<string | null>(null)

  const handleChange = (e: React.ChangeEvent<HTMLInputElement | HTMLSelectElement>) => {
    setForm((prev) => ({ ...prev, [e.target.name]: e.target.value }))
  }

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setError(null)
    try {
      if (isEdit && account) {
        await updateMutation.mutateAsync({
          id: account.id,
          data: {
            name: form.name,
            account_type: form.account_type,
            institution_name: form.institution_name || undefined,
            account_number_last4: form.account_number_last4 || undefined,
          },
        })
      } else {
        await createMutation.mutateAsync({
          name: form.name,
          account_type: form.account_type,
          initial_balance: form.initial_balance,
          institution_name: form.institution_name || undefined,
          account_number_last4: form.account_number_last4 || undefined,
        })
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

  const isPending = createMutation.isPending || updateMutation.isPending

  return (
    <form onSubmit={handleSubmit} className="space-y-4">
      <Input id="name" name="name" label="Account Name" value={form.name} onChange={handleChange} required />
      <Select id="account_type" name="account_type" label="Account Type" value={form.account_type} onChange={handleChange} options={accountTypes} />
      {!isEdit && (
        <Input id="initial_balance" name="initial_balance" label="Initial Balance" type="number" step="0.01" min="0" value={form.initial_balance} onChange={handleChange} />
      )}
      <Input id="institution_name" name="institution_name" label="Institution" value={form.institution_name} onChange={handleChange} placeholder="e.g. SBI, HDFC" />
      <Input id="account_number_last4" name="account_number_last4" label="Last 4 Digits" value={form.account_number_last4} onChange={handleChange} maxLength={4} placeholder="e.g. 1234" />
      {error && (
        <div className="rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">
          {error}
        </div>
      )}
      <div className="flex gap-3 pt-4">
        <Button type="submit" loading={isPending} className="flex-1">{isEdit ? 'Update' : 'Create'} Account</Button>
        <Button type="button" variant="outline" onClick={onCancel}>Cancel</Button>
      </div>
    </form>
  )
}
