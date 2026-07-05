import type { UUID } from './common.ts'
import type { TransactionType } from './transaction.ts'

export type RecurrenceFrequency = 'daily' | 'weekly' | 'biweekly' | 'monthly' | 'quarterly' | 'semi_annual' | 'annual'
export type RecurringStatus = 'active' | 'paused' | 'cancelled' | 'completed'
export type OccurrenceStatus = 'pending_approval' | 'approved' | 'skipped' | 'posted'

export type RecurringCategory =
  | 'salary' | 'rent' | 'emi' | 'sip' | 'insurance_premium'
  | 'utility' | 'subscription' | 'tax_payment' | 'maintenance' | 'other'
  | 'freelance' | 'business_income' | 'rental_income' | 'dividend_income'
  | 'interest_income' | 'capital_gains' | 'pension'

export const RECURRING_CATEGORY_LABELS: Record<RecurringCategory, string> = {
  salary: 'Salary',
  rent: 'Rent',
  emi: 'EMI',
  sip: 'SIP',
  insurance_premium: 'Insurance Premium',
  utility: 'Utility',
  subscription: 'Subscription',
  tax_payment: 'Tax Payment',
  maintenance: 'Maintenance',
  other: 'Other',
  freelance: 'Freelance',
  business_income: 'Business Income',
  rental_income: 'Rental Income',
  dividend_income: 'Dividend Income',
  interest_income: 'Interest Income',
  capital_gains: 'Capital Gains',
  pension: 'Pension',
}

export const FREQUENCY_LABELS: Record<RecurrenceFrequency, string> = {
  daily: 'Daily',
  weekly: 'Weekly',
  biweekly: 'Bi-Weekly',
  monthly: 'Monthly',
  quarterly: 'Quarterly',
  semi_annual: 'Semi-Annual',
  annual: 'Annual',
}

export interface RecurringRule {
  id: UUID
  name: string
  transaction_type: TransactionType
  amount: string
  currency: string
  account: UUID
  account_name?: string
  to_account: UUID | null
  category: UUID | null
  category_name?: string
  frequency: RecurrenceFrequency
  start_date: string
  end_date: string | null
  next_occurrence: string | null
  recurring_category: RecurringCategory
  linked_investment: UUID | null
  linked_liability: UUID | null
  linked_rule: UUID | null
  linked_investment_name: string | null
  linked_liability_name: string | null
  linked_rule_name: string | null
  status: RecurringStatus
  paused_until: string | null
  auto_post: boolean
  description: string
  metadata: Record<string, unknown>
  created_at: string
  updated_at: string
}

export interface RecurringRuleCreateRequest {
  name: string
  transaction_type: TransactionType
  amount: string
  account: UUID
  to_account?: UUID
  category?: UUID
  frequency: RecurrenceFrequency
  start_date: string
  end_date?: string
  recurring_category?: RecurringCategory
  linked_investment?: UUID
  linked_liability?: UUID
  linked_rule?: UUID
  auto_post?: boolean
  description?: string
  metadata?: Record<string, unknown>
}

export interface RecurringInstance {
  id: UUID
  rule: UUID
  rule_name?: string
  scheduled_date: string
  amount: string
  status: OccurrenceStatus
  recurring_category?: RecurringCategory
  posted_transaction: UUID | null
  approved_at: string | null
  skipped_at: string | null
  skip_reason: string
  created_at: string
}

export const INCOME_CATEGORIES: RecurringCategory[] = [
  'salary', 'freelance', 'business_income', 'rental_income',
  'dividend_income', 'interest_income', 'capital_gains', 'pension',
]

export interface TaxIntegrationRequest {
  income_rule_id: string
  income_type: string
  regime: 'new' | 'old'
  financial_year: number
  salary_components?: Record<string, unknown>
  deductions?: Record<string, unknown>
  tax_strategy: 'monthly' | 'quarterly' | 'annual'
  account: string
  category?: string
  auto_post?: boolean
}

export interface TaxIntegrationResponse {
  tax_result: Record<string, unknown>
  schedule: {
    remaining_tax: number
    strategy: string
    per_payment_amount: number
    frequency: string
    first_payment_date: string
    total_payments: number
    payments: Array<{ date: string; amount: number }>
    note?: string
  }
  income_rule_id: string
  tax_payment_rule?: RecurringRule
}

export interface ApproveInstanceRequest {
  amount?: string
  date?: string
  description?: string
}
