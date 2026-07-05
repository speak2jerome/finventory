export interface CalendarEvent {
  id: string
  title: string
  date: string
  type: 'recurring' | 'goal_target' | 'liability_due'
  amount: string
  status?: string
  metadata?: Record<string, unknown>
}

export interface CalendarMonth {
  year: number
  month: number
  events: CalendarEvent[]
}
