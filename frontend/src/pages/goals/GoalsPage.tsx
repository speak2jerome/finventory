import { useState } from 'react'
import { Plus, Target, Trophy } from 'lucide-react'
import { Button } from '@/components/ui/Button.tsx'
import { Badge } from '@/components/ui/Badge.tsx'
import { Modal } from '@/components/ui/Modal.tsx'
import { Skeleton } from '@/components/ui/Skeleton.tsx'
import { EmptyState } from '@/components/ui/EmptyState.tsx'
import { ProgressBar } from '@/components/ui/ProgressBar.tsx'
import { CurrencyDisplay } from '@/components/data/CurrencyDisplay.tsx'
import { useGoals } from '@/hooks/useGoals.ts'
import { GoalForm } from './GoalForm.tsx'
import { formatCurrency, formatDate } from '@/lib/formatters.ts'
import type { Goal } from '@/types/goal.ts'
import { GOAL_TYPE_LABELS } from '@/types/goal.ts'

function GoalCard({ goal }: { goal: Goal }) {
  const target = parseFloat(goal.target_amount)
  const current = parseFloat(goal.current_amount)
  const progress = target > 0 ? (current / target) * 100 : 0
  const remaining = target - current

  return (
    <div className="rounded-xl border border-gray-200 bg-white p-5 shadow-sm">
      <div className="flex items-start justify-between mb-3">
        <div className="flex items-center gap-3">
          <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-accent-50 text-accent-600 text-lg">
            {goal.icon || '🎯'}
          </div>
          <div>
            <h3 className="font-semibold text-gray-900">{goal.name}</h3>
            {goal.target_date && <p className="text-xs text-gray-500">Target: {formatDate(goal.target_date)}</p>}
          </div>
        </div>
        <div className="flex items-center gap-1.5">
          <Badge variant={goal.status === 'achieved' ? 'success' : goal.status === 'abandoned' ? 'danger' : 'info'}>
            {goal.status}
          </Badge>
          <Badge variant="outline">
            {GOAL_TYPE_LABELS[goal.goal_type] ?? goal.goal_type}
          </Badge>
        </div>
      </div>

      <div className="mb-3">
        <div className="flex items-baseline justify-between mb-1">
          <CurrencyDisplay amount={current} size="sm" />
          <span className="text-xs text-gray-500">of {formatCurrency(target)}</span>
        </div>
        <ProgressBar
          value={progress}
          color={goal.status === 'achieved' ? 'success' : progress > 75 ? 'accent' : 'primary'}
        />
      </div>

      {goal.status === 'active' && remaining > 0 && (
        <p className="text-xs text-gray-500">{formatCurrency(remaining)} remaining</p>
      )}

      {goal.status === 'achieved' && (
        <div className="flex items-center gap-1 text-xs text-success-600 font-medium">
          <Trophy className="h-3.5 w-3.5" />
          Goal achieved!
        </div>
      )}
    </div>
  )
}

export function GoalsPage() {
  const { data, isLoading } = useGoals({ page_size: 100 })
  const [modalOpen, setModalOpen] = useState(false)

  const goals = data?.results ?? []
  const active = goals.filter((g) => g.status === 'active')
  const completed = goals.filter((g) => g.status !== 'active')

  return (
    <div className="page-container">
      <div className="page-header flex items-center justify-between">
        <div>
          <h1 className="page-title">Goals</h1>
          <p className="page-description">Track your savings goals and milestones</p>
        </div>
        <Button onClick={() => setModalOpen(true)}>
          <Plus className="h-4 w-4" />
          New Goal
        </Button>
      </div>

      {isLoading ? (
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {Array.from({ length: 4 }).map((_, i) => <Skeleton key={i} className="h-[180px] rounded-xl" />)}
        </div>
      ) : goals.length === 0 ? (
        <EmptyState icon={<Target className="h-12 w-12" />} title="No goals yet" description="Set financial goals and track your progress towards them" action={<Button onClick={() => setModalOpen(true)}>Create First Goal</Button>} />
      ) : (
        <div className="space-y-8">
          {active.length > 0 && (
            <div>
              <h2 className="mb-4 text-lg font-semibold text-gray-900">Active Goals</h2>
              <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
                {active.map((g) => <GoalCard key={g.id} goal={g} />)}
              </div>
            </div>
          )}
          {completed.length > 0 && (
            <div>
              <h2 className="mb-4 text-lg font-semibold text-gray-900">Completed</h2>
              <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
                {completed.map((g) => <GoalCard key={g.id} goal={g} />)}
              </div>
            </div>
          )}
        </div>
      )}

      <Modal open={modalOpen} onOpenChange={setModalOpen} title="Create Goal" description="Set a new financial goal">
        <GoalForm onSuccess={() => setModalOpen(false)} onCancel={() => setModalOpen(false)} />
      </Modal>
    </div>
  )
}
