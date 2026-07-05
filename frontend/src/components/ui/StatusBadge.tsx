import { Badge } from './Badge.tsx'

type StatusType = 'posted' | 'pending' | 'voided' | 'active' | 'paused' | 'cancelled' | 'completed' | 'pending_approval' | 'approved' | 'skipped' | 'achieved' | 'abandoned'

const statusConfig: Record<StatusType, { label: string; variant: 'success' | 'warning' | 'danger' | 'info' | 'default' }> = {
  posted: { label: 'Posted', variant: 'success' },
  pending: { label: 'Pending', variant: 'warning' },
  voided: { label: 'Voided', variant: 'danger' },
  active: { label: 'Active', variant: 'success' },
  paused: { label: 'Paused', variant: 'warning' },
  cancelled: { label: 'Cancelled', variant: 'danger' },
  completed: { label: 'Completed', variant: 'info' },
  pending_approval: { label: 'Pending Approval', variant: 'warning' },
  approved: { label: 'Approved', variant: 'success' },
  skipped: { label: 'Skipped', variant: 'default' },
  achieved: { label: 'Achieved', variant: 'success' },
  abandoned: { label: 'Abandoned', variant: 'danger' },
}

interface StatusBadgeProps {
  status: string
}

export function StatusBadge({ status }: StatusBadgeProps) {
  const config = statusConfig[status as StatusType] ?? { label: status, variant: 'default' as const }
  return <Badge variant={config.variant}>{config.label}</Badge>
}
