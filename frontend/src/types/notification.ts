import type { UUID } from './common.ts'

export type NotificationType =
  | 'recurring_due'
  | 'goal_milestone'
  | 'budget_alert'
  | 'liability_due'
  | 'system'

export interface Notification {
  id: UUID
  notification_type: NotificationType
  title: string
  message: string
  is_read: boolean
  action_url: string
  related_object_type: string
  related_object_id: string
  created_at: string
}

export interface UnreadCount {
  count: number
}
