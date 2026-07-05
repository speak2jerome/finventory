import { useState } from 'react'
import { Check, X, CheckCheck, Clock, AlertCircle } from 'lucide-react'
import { Button } from '@/components/ui/Button.tsx'
import { Input } from '@/components/ui/Input.tsx'
import { Badge } from '@/components/ui/Badge.tsx'
import { Skeleton } from '@/components/ui/Skeleton.tsx'
import { EmptyState } from '@/components/ui/EmptyState.tsx'
import { CurrencyDisplay } from '@/components/data/CurrencyDisplay.tsx'
import { useUpcomingInstances, useApproveInstance, useSkipInstance, useGenerateRecurring } from '@/hooks/useRecurring.ts'
import { formatDate } from '@/lib/formatters.ts'
import type { RecurringInstance } from '@/types/recurring.ts'

function ApprovalCard({ instance }: { instance: RecurringInstance }) {
  const approveMutation = useApproveInstance()
  const skipMutation = useSkipInstance()
  const [editAmount, setEditAmount] = useState(instance.amount)
  const [showEdit, setShowEdit] = useState(false)
  const [skipReason, setSkipReason] = useState('')
  const [showSkip, setShowSkip] = useState(false)

  const isPending = instance.status === 'pending_approval'

  const handleApprove = () => {
    const data = editAmount !== instance.amount ? { amount: editAmount } : undefined
    approveMutation.mutate({ id: instance.id, data })
  }

  const handleSkip = () => {
    skipMutation.mutate({ id: instance.id, reason: skipReason || undefined })
  }

  return (
    <div className="rounded-xl border border-gray-200 bg-white p-5 shadow-sm">
      <div className="flex items-start justify-between mb-3">
        <div>
          <h3 className="font-semibold text-gray-900">{instance.rule_name}</h3>
          <p className="text-sm text-gray-500">{formatDate(instance.scheduled_date)}</p>
        </div>
        <Badge variant={isPending ? 'warning' : instance.status === 'posted' ? 'success' : 'default'}>
          {instance.status.replaceAll('_', ' ')}
        </Badge>
      </div>

      <div className="mb-4">
        <CurrencyDisplay amount={instance.amount} size="lg" />
      </div>

      {isPending && !showEdit && !showSkip && (
        <div className="flex gap-2">
          <Button size="sm" onClick={handleApprove} loading={approveMutation.isPending}>
            <Check className="h-4 w-4" />
            Approve
          </Button>
          <Button size="sm" variant="outline" onClick={() => setShowEdit(true)}>
            Edit & Approve
          </Button>
          <Button size="sm" variant="ghost" onClick={() => setShowSkip(true)} className="text-gray-500">
            <X className="h-4 w-4" />
            Skip
          </Button>
        </div>
      )}

      {showEdit && (
        <div className="space-y-3 rounded-lg bg-gray-50 p-3">
          <Input
            label="Adjusted Amount"
            type="number"
            step="0.01"
            value={editAmount}
            onChange={(e) => setEditAmount(e.target.value)}
          />
          <div className="flex gap-2">
            <Button size="sm" onClick={handleApprove} loading={approveMutation.isPending}>Approve</Button>
            <Button size="sm" variant="ghost" onClick={() => { setShowEdit(false); setEditAmount(instance.amount) }}>Cancel</Button>
          </div>
        </div>
      )}

      {showSkip && (
        <div className="space-y-3 rounded-lg bg-gray-50 p-3">
          <Input
            label="Skip Reason (optional)"
            value={skipReason}
            onChange={(e) => setSkipReason(e.target.value)}
            placeholder="e.g. Holiday month"
          />
          <div className="flex gap-2">
            <Button size="sm" variant="danger" onClick={handleSkip} loading={skipMutation.isPending}>Confirm Skip</Button>
            <Button size="sm" variant="ghost" onClick={() => setShowSkip(false)}>Cancel</Button>
          </div>
        </div>
      )}
    </div>
  )
}

export function ApprovalsPage() {
  const { data: instances, isLoading } = useUpcomingInstances()
  const generateMutation = useGenerateRecurring()
  const approveMutation = useApproveInstance()

  const pending = instances?.filter((i) => i.status === 'pending_approval') ?? []
  const others = instances?.filter((i) => i.status !== 'pending_approval') ?? []

  const [bulkProgress, setBulkProgress] = useState<{ done: number; failed: number; total: number } | null>(null)

  const handleBulkApprove = async () => {
    let done = 0
    let failed = 0
    const total = pending.length
    setBulkProgress({ done, failed, total })

    for (const instance of pending) {
      try {
        await approveMutation.mutateAsync({ id: instance.id })
        done++
      } catch {
        failed++
      }
      setBulkProgress({ done, failed, total })
    }

    setTimeout(() => setBulkProgress(null), 3000)
  }

  return (
    <div className="page-container">
      <div className="page-header flex items-center justify-between">
        <div>
          <h1 className="page-title">Approvals</h1>
          <p className="page-description">
            {pending.length} pending approval{pending.length !== 1 ? 's' : ''}
          </p>
        </div>
        <div className="flex gap-2">
          <Button variant="outline" onClick={() => generateMutation.mutate(7)} loading={generateMutation.isPending}>
            Generate
          </Button>
          {pending.length > 1 && (
            <Button onClick={handleBulkApprove} loading={approveMutation.isPending}>
              <CheckCheck className="h-4 w-4" />
              Approve All ({pending.length})
            </Button>
          )}
        </div>
      </div>

      {bulkProgress && (
        <div className="mb-4 rounded-lg border border-blue-200 bg-blue-50 p-3 text-sm">
          Approving: {bulkProgress.done}/{bulkProgress.total} done
          {bulkProgress.failed > 0 && <span className="text-red-600"> ({bulkProgress.failed} failed)</span>}
        </div>
      )}

      {isLoading ? (
        <div className="grid grid-cols-1 gap-4 md:grid-cols-2 lg:grid-cols-3">
          {Array.from({ length: 6 }).map((_, i) => <Skeleton key={i} className="h-[200px] rounded-xl" />)}
        </div>
      ) : pending.length === 0 && others.length === 0 ? (
        <EmptyState
          icon={<Clock className="h-12 w-12" />}
          title="No pending approvals"
          description="Generate recurring instances or create recurring templates first"
          action={<Button onClick={() => generateMutation.mutate(7)} loading={generateMutation.isPending}>Generate Now</Button>}
        />
      ) : (
        <div className="space-y-8">
          {pending.length > 0 && (
            <div>
              <h2 className="mb-4 flex items-center gap-2 text-lg font-semibold text-gray-900">
                <AlertCircle className="h-5 w-5 text-warning-500" />
                Pending Approval
              </h2>
              <div className="grid grid-cols-1 gap-4 md:grid-cols-2 lg:grid-cols-3">
                {pending.map((instance) => (
                  <ApprovalCard key={instance.id} instance={instance} />
                ))}
              </div>
            </div>
          )}

          {others.length > 0 && (
            <div>
              <h2 className="mb-4 text-lg font-semibold text-gray-900">Recently Processed</h2>
              <div className="grid grid-cols-1 gap-4 md:grid-cols-2 lg:grid-cols-3">
                {others.map((instance) => (
                  <ApprovalCard key={instance.id} instance={instance} />
                ))}
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  )
}
