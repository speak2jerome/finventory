import type { UUID } from './common.ts'

export type LiabilityType =
  | 'home_loan' | 'lap' | 'vehicle_loan' | 'education_loan' | 'personal_loan'
  | 'gold_loan' | 'credit_card' | 'bnpl' | 'loan_against_securities'
  | 'informal' | 'other'

export const LIABILITY_TYPE_LABELS: Record<LiabilityType, string> = {
  home_loan: 'Home Loan',
  lap: 'Loan Against Property',
  vehicle_loan: 'Vehicle Loan',
  education_loan: 'Education Loan',
  personal_loan: 'Personal Loan',
  gold_loan: 'Gold Loan',
  credit_card: 'Credit Card',
  bnpl: 'Buy Now Pay Later',
  loan_against_securities: 'Loan Against Securities',
  informal: 'Informal Borrowing',
  other: 'Other',
}

export interface Liability {
  id: UUID
  name: string
  liability_type: LiabilityType
  lender_name: string
  original_amount: string
  current_balance: string
  interest_rate: string
  tenure_months: number | null
  emi_amount: string | null
  start_date: string
  end_date: string | null
  payment_account: UUID | null
  payment_account_name?: string
  is_active: boolean
  metadata: Record<string, unknown>
  notes: string
  progress_pct?: number
  closure_reason: string | null
  closed_at: string | null
  closure_notes: string
  created_at: string
  updated_at: string
}

export interface LiabilityCreateRequest {
  name: string
  liability_type: LiabilityType
  lender_name?: string
  original_amount: string
  current_balance?: string
  interest_rate?: string
  tenure_months?: number
  emi_amount?: string
  start_date: string
  end_date?: string
  payment_account?: UUID
  metadata?: Record<string, unknown>
  notes?: string
}

export interface LiabilityPayment {
  id: UUID
  liability: UUID
  amount: string
  principal_amount: string
  interest_amount: string
  date: string
  ledger_transaction: UUID | null
  notes: string
  created_at: string
}

export interface LiabilityPaymentRequest {
  amount: string
  principal_amount?: string
  interest_amount?: string
  date: string
  notes?: string
}

export interface PayoffProjection {
  months_to_payoff: number | null
  total_interest: string | null
  payoff_date: string | null
}

export interface DebtSummary {
  total_outstanding: string
  total_emi: string
  liabilities_count: number
}

export interface AmortizationEntry {
  month: number
  opening_balance: number
  emi: number
  principal: number
  interest: number
  closing_balance: number
  cumulative_interest: number
}

export interface LiabilityCalculations {
  amortization_summary?: {
    total_interest: number
    total_payment: number
    months_remaining: number
  }
  amortization_next_12?: AmortizationEntry[]
  payoff_projection?: {
    months_at_minimum: number | null
    total_at_minimum: number | null
    total_interest_at_minimum: number | null
  }
  tax_benefits?: Array<{
    section: string
    description: string
    max_deduction: number | null
    annual_deduction?: number
  }>
}

export interface RestructureLiabilityRequest {
  emi_amount?: string
  interest_rate?: string
  tenure_months?: number
  top_up_amount?: string
}

export interface CloseLiabilityRequest {
  closure_reason: string
  closure_notes?: string
  settlement_amount?: string
  cancel_recurring?: boolean
  foreclosure_charges?: ForeclosureCharges
}

export interface ForeclosureCharges {
  outstanding_principal: number
  accrued_interest: number
  prepayment_penalty: number
  prepayment_penalty_pct: number
  processing_fee: number
  gst: number
  other_charges: { name: string; amount: number }[]
  total_foreclosure_amount: number
}

export interface CCStatement {
  id: string
  statement_date: string
  due_date: string
  total_due: string
  minimum_due: string
  emi_component: string
  regular_component: string
  amount_paid: string
  status: 'pending' | 'paid' | 'partial' | 'overdue'
  created_at: string
}

export interface CCPaymentRequest {
  amount: string
  date: string
  statement_id?: string
  payment_type: 'full' | 'minimum' | 'custom'
  notes?: string
}

export interface CreateCCEMIRequest {
  purchase_description: string
  amount: string
  tenure_months: number
  interest_rate?: string
  processing_fee?: string
}

export const LIABILITY_CLOSURE_REASONS: Record<LiabilityType, { value: string; label: string }[]> = {
  home_loan: [
    { value: 'fully_paid', label: 'Fully Paid' },
    { value: 'foreclosure', label: 'Foreclosure/Prepayment' },
    { value: 'balance_transfer', label: 'Balance Transfer' },
    { value: 'written_off', label: 'Written Off' },
    { value: 'default', label: 'Default' },
    { value: 'other', label: 'Other' },
  ],
  lap: [
    { value: 'fully_paid', label: 'Fully Paid' },
    { value: 'foreclosure', label: 'Foreclosure/Prepayment' },
    { value: 'balance_transfer', label: 'Balance Transfer' },
    { value: 'written_off', label: 'Written Off' },
    { value: 'default', label: 'Default' },
    { value: 'other', label: 'Other' },
  ],
  vehicle_loan: [
    { value: 'fully_paid', label: 'Fully Paid' },
    { value: 'foreclosure', label: 'Foreclosure/Prepayment' },
    { value: 'balance_transfer', label: 'Balance Transfer' },
    { value: 'collateral_sold', label: 'Vehicle Repossessed' },
    { value: 'default', label: 'Default' },
    { value: 'other', label: 'Other' },
  ],
  education_loan: [
    { value: 'fully_paid', label: 'Fully Paid' },
    { value: 'foreclosure', label: 'Foreclosure/Prepayment' },
    { value: 'written_off', label: 'Written Off' },
    { value: 'default', label: 'Default' },
    { value: 'other', label: 'Other' },
  ],
  personal_loan: [
    { value: 'fully_paid', label: 'Fully Paid' },
    { value: 'foreclosure', label: 'Foreclosure/Prepayment' },
    { value: 'balance_transfer', label: 'Balance Transfer' },
    { value: 'written_off', label: 'Written Off' },
    { value: 'settled', label: 'Settled for Less' },
    { value: 'default', label: 'Default' },
    { value: 'other', label: 'Other' },
  ],
  gold_loan: [
    { value: 'fully_paid', label: 'Fully Paid' },
    { value: 'foreclosure', label: 'Foreclosure/Prepayment' },
    { value: 'collateral_sold', label: 'Gold Auctioned' },
    { value: 'default', label: 'Default' },
    { value: 'other', label: 'Other' },
  ],
  credit_card: [
    { value: 'fully_paid', label: 'Paid Off & Closed' },
    { value: 'card_cancelled', label: 'Card Cancelled' },
    { value: 'balance_transfer', label: 'Balance Transfer' },
    { value: 'settled', label: 'Settled for Less' },
    { value: 'other', label: 'Other' },
  ],
  bnpl: [
    { value: 'fully_paid', label: 'Fully Paid' },
    { value: 'settled', label: 'Settled/Disputed' },
    { value: 'other', label: 'Other' },
  ],
  loan_against_securities: [
    { value: 'fully_paid', label: 'Fully Repaid' },
    { value: 'collateral_sold', label: 'Margin Call Liquidation' },
    { value: 'default', label: 'Default' },
    { value: 'other', label: 'Other' },
  ],
  informal: [
    { value: 'fully_paid', label: 'Fully Repaid' },
    { value: 'forgiven', label: 'Forgiven/Waived' },
    { value: 'settled', label: 'Partially Settled' },
    { value: 'other', label: 'Other' },
  ],
  other: [
    { value: 'fully_paid', label: 'Fully Paid' },
    { value: 'other', label: 'Other' },
  ],
}
