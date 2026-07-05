import { useState } from 'react'
import { Button } from '@/components/ui/Button.tsx'
import { Input } from '@/components/ui/Input.tsx'
import { Select } from '@/components/ui/Select.tsx'
import { useCreateGoal } from '@/hooks/useGoals.ts'
import { GOAL_TYPE_LABELS } from '@/types/goal.ts'
import type { GoalType } from '@/types/goal.ts'
import MetadataFormFields from '@/components/form/MetadataFormFields.tsx'
import { goalFieldDefs } from '@/schemas/metadata/fieldDefs.ts'

const goalTypes = Object.entries(GOAL_TYPE_LABELS).map(([value, label]) => ({ value: value as GoalType, label }))

interface GoalFormProps {
  onSuccess: () => void
  onCancel: () => void
}

export function GoalForm({ onSuccess, onCancel }: GoalFormProps) {
  const createMutation = useCreateGoal()
  const [form, setForm] = useState({
    name: '',
    goal_type: 'custom' as GoalType,
    target_amount: '',
    target_date: '',
    icon: '',
    color: '',
  })

  const [metadata, setMetadata] = useState<Record<string, unknown>>({})
  const [error, setError] = useState<string | null>(null)

  const handleChange = (e: React.ChangeEvent<HTMLInputElement | HTMLSelectElement>) => {
    const { name, value } = e.target
    setForm((prev) => ({ ...prev, [name]: value }))
    if (name === 'goal_type') {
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
        goal_type: form.goal_type,
        target_amount: form.target_amount,
        target_date: form.target_date || undefined,
        icon: form.icon || undefined,
        color: form.color || undefined,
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

  return (
    <form onSubmit={handleSubmit} className="space-y-4">
      <Input id="name" name="name" label="Goal Name" value={form.name} onChange={handleChange} required placeholder="e.g. Emergency Fund" />
      <Select id="goal_type" name="goal_type" label="Goal Type" value={form.goal_type} onChange={handleChange} options={goalTypes} />
      <Input id="target_amount" name="target_amount" label="Target Amount" type="number" step="0.01" min="1" value={form.target_amount} onChange={handleChange} required />
      <Input id="target_date" name="target_date" label="Target Date (optional)" type="date" value={form.target_date} onChange={handleChange} />
      <Input id="icon" name="icon" label="Icon (emoji)" value={form.icon} onChange={handleChange} placeholder="e.g. 🏠 🚗 ✈️" />
      <MetadataFormFields
        schema={goalFieldDefs[form.goal_type] ?? {}}
        values={metadata}
        onChange={handleMetadataChange}
      />
      {error && (
        <div className="rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">
          {error}
        </div>
      )}
      <div className="flex gap-3 pt-4">
        <Button type="submit" loading={createMutation.isPending} className="flex-1">Create Goal</Button>
        <Button type="button" variant="outline" onClick={onCancel}>Cancel</Button>
      </div>
    </form>
  )
}
