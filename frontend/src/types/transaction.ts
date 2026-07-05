import type { UUID } from './common.ts'

export type TransactionType =
  | 'income'
  | 'expense'
  | 'transfer'
  | 'investment_buy'
  | 'investment_sell'
  | 'liability_payment'
  | 'adjustment'

export type TransactionStatus = 'pending' | 'posted' | 'voided'

export interface Transaction {
  id: UUID
  transaction_type: TransactionType
  status: TransactionStatus
  amount: string
  currency: string
  date: string
  description: string
  notes: string
  account: UUID
  account_name?: string
  to_account: UUID | null
  to_account_name?: string
  category: UUID | null
  category_name?: string
  recurring_instance: UUID | null
  investment_holding: UUID | null
  liability: UUID | null
  reference_number: string
  created_at: string
  updated_at: string
}

export interface TransactionCreateRequest {
  transaction_type: TransactionType
  amount: string
  date: string
  description: string
  notes?: string
  account: UUID
  to_account?: UUID
  category?: UUID
  status?: TransactionStatus
}

export interface TransactionUpdateRequest {
  description?: string
  notes?: string
  category?: UUID
  date?: string
}

export interface TransactionSummary {
  total_income: string
  total_expenses: string
  net: string
  period_start: string
  period_end: string
  monthly_breakdown?: { month: string; income: number; expenses: number }[]
}

export interface TransactionFilters {
  transaction_type?: TransactionType
  status?: TransactionStatus
  account?: UUID
  category?: UUID
  date_from?: string
  date_to?: string
  search?: string
  ordering?: string
  page?: number
  page_size?: number
}
