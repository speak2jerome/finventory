export interface GoalSeekInput {
  name: string
  type: 'decimal' | 'integer' | 'date' | 'percentage' | 'select'
  label: string
  required: boolean
  min?: number
  max?: number
  default?: unknown
  options?: { value: string; label: string }[]
}

export interface GoalSeekScenario {
  key: string
  label: string
  description: string
  inputs: GoalSeekInput[]
  can_create_goal: boolean
  result_labels: Record<string, string>
}

export interface GoalSeekResult {
  scenario: string
  results: Record<string, number | string>
  can_create_goal: boolean
  suggested_goal?: {
    name: string
    goal_type: string
  }
  suggested_recurring?: {
    amount: string
    frequency: string
  }
}

export interface CreateGoalFromSeekRequest {
  instrument_type: 'investment' | 'liability'
  instrument_id: string
  scenario: string
  goal_name: string
  goal_type: string
  target_amount?: string
  target_date?: string
  create_recurring: boolean
  recurring_amount?: string
  recurring_frequency?: string
  recurring_account?: string
}
