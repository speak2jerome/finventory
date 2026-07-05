import type { UUID } from './common.ts'

export type GoalStatus = 'active' | 'achieved' | 'abandoned'

export type GoalType =
  | 'emergency_fund' | 'retirement' | 'child_education' | 'home_purchase'
  | 'vehicle_purchase' | 'wedding' | 'vacation' | 'debt_freedom' | 'custom'

export const GOAL_TYPE_LABELS: Record<GoalType, string> = {
  emergency_fund: 'Emergency Fund',
  retirement: 'Retirement',
  child_education: 'Child Education',
  home_purchase: 'Home Purchase',
  vehicle_purchase: 'Vehicle Purchase',
  wedding: 'Wedding',
  vacation: 'Vacation',
  debt_freedom: 'Debt Freedom',
  custom: 'Custom',
}

export interface Goal {
  id: UUID
  name: string
  goal_type: GoalType
  target_amount: string
  current_amount: string
  currency: string
  target_date: string | null
  status: GoalStatus
  linked_account: UUID | null
  linked_account_name?: string
  linked_liabilities?: UUID[]
  icon: string
  color: string
  metadata: Record<string, unknown>
  notes: string
  progress_pct?: number
  created_at: string
  updated_at: string
}

export interface GoalCreateRequest {
  name: string
  goal_type?: GoalType
  target_amount: string
  currency?: string
  target_date?: string
  linked_account?: UUID
  linked_liabilities?: UUID[]
  icon?: string
  color?: string
  metadata?: Record<string, unknown>
  notes?: string
}

export interface GoalContribution {
  id: UUID
  goal: UUID
  amount: string
  date: string
  ledger_transaction: UUID | null
  notes: string
  created_at: string
}

export interface GoalProgress {
  percentage: number
  remaining: string
  monthly_needed: string | null
  on_track: boolean | null
}

export interface GoalCalculations {
  [key: string]: unknown
}
