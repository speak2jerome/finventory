import type { UUID } from './common.ts'

export type InvestmentType =
  | 'stock' | 'mutual_fund' | 'sip' | 'fixed_deposit' | 'recurring_deposit'
  | 'ppf' | 'epf' | 'nps' | 'ssy' | 'scss' | 'nsc' | 'kvp'
  | 'sgb' | 'digital_gold' | 'real_estate' | 'ulip'
  | 'corporate_bond' | 'govt_bond' | 'reit' | 'invit' | 'p2p_lending' | 'crypto'

export type InvestmentAction = 'buy' | 'sell' | 'dividend'

export const INVESTMENT_TYPE_LABELS: Record<InvestmentType, string> = {
  stock: 'Stock',
  mutual_fund: 'Mutual Fund',
  sip: 'SIP',
  fixed_deposit: 'Fixed Deposit',
  recurring_deposit: 'Recurring Deposit',
  ppf: 'PPF',
  epf: 'EPF',
  nps: 'NPS',
  ssy: 'SSY',
  scss: 'SCSS',
  nsc: 'NSC',
  kvp: 'KVP',
  sgb: 'Sovereign Gold Bond',
  digital_gold: 'Digital Gold',
  real_estate: 'Real Estate',
  ulip: 'ULIP',
  corporate_bond: 'Corporate Bond',
  govt_bond: 'Government Bond',
  reit: 'REIT',
  invit: 'InvIT',
  p2p_lending: 'P2P Lending',
  crypto: 'Crypto',
}

// Group types for UI tabs
export const INVESTMENT_TYPE_GROUPS: Record<string, InvestmentType[]> = {
  'Equity': ['stock', 'mutual_fund', 'sip', 'reit', 'invit'],
  'Fixed Income': ['fixed_deposit', 'recurring_deposit', 'corporate_bond', 'govt_bond', 'p2p_lending'],
  'Tax Saving': ['ppf', 'epf', 'nps', 'ssy', 'scss', 'nsc', 'kvp', 'ulip'],
  'Gold': ['sgb', 'digital_gold'],
  'Real Estate': ['real_estate'],
  'Alternatives': ['crypto'],
}

export interface InvestmentHolding {
  id: UUID
  name: string
  investment_type: InvestmentType
  account: UUID
  account_name?: string
  provider: string
  principal_amount: string
  current_value: string
  expected_return_rate: string
  currency: string
  start_date: string | null
  end_date: string | null
  is_recurring: boolean
  recurring_amount: string | null
  recurring_day: number | null
  metadata: Record<string, unknown>
  is_active: boolean
  notes: string
  gain_loss?: string
  closure_reason: string | null
  closed_at: string | null
  closure_notes: string
  created_at: string
  updated_at: string
}

export interface InvestmentHoldingCreateRequest {
  name: string
  investment_type: InvestmentType
  account: UUID
  provider?: string
  principal_amount?: string
  current_value?: string
  expected_return_rate?: string
  currency?: string
  start_date?: string
  end_date?: string
  is_recurring?: boolean
  recurring_amount?: string
  recurring_day?: number
  metadata?: Record<string, unknown>
  notes?: string
}

export interface InvestmentTransaction {
  id: UUID
  holding: UUID
  holding_name?: string
  action: InvestmentAction
  amount: string
  units: string | null
  price_per_unit: string | null
  date: string
  ledger_transaction: UUID | null
  fees: string
  notes: string
  created_at: string
}

export interface InvestmentBuyRequest {
  amount: string
  units?: string
  price_per_unit?: string
  date: string
  fees?: string
  notes?: string
}

export interface InvestmentSellRequest {
  amount: string
  units?: string
  price_per_unit?: string
  date: string
  fees?: string
  notes?: string
}

export interface PortfolioSummary {
  total_invested: string
  total_current_value: string
  total_gain_loss: string
  return_pct: string
  holdings_count: number
  by_type: Record<string, { count: number; invested: string; current_value: string; gain_loss: string }>
  allocation: {
    equity: string
    debt: string
    gold: string
    real_estate: string
    alternatives: string
  }
  tax_advantaged_total: string
}

export interface InvestmentCalculations {
  [key: string]: unknown
}

export interface RestructureHoldingRequest {
  recurring_amount?: string
  expected_return_rate?: string
  end_date?: string
}

export interface CloseHoldingRequest {
  closure_reason: string
  closure_notes?: string
  settlement_amount?: string
  cancel_recurring?: boolean
}

export const INVESTMENT_CLOSURE_REASONS: Record<InvestmentType, { value: string; label: string }[]> = {
  stock: [
    { value: 'sold', label: 'Sold' },
    { value: 'transferred', label: 'Transferred/Gifted' },
    { value: 'corporate_action', label: 'Corporate Action' },
    { value: 'delisted', label: 'Delisted' },
    { value: 'default', label: 'Default/Write-off' },
    { value: 'other', label: 'Other' },
  ],
  mutual_fund: [
    { value: 'redeemed', label: 'Redeemed' },
    { value: 'switched', label: 'Switched Fund' },
    { value: 'transferred', label: 'Transferred' },
    { value: 'other', label: 'Other' },
  ],
  sip: [
    { value: 'sip_completed', label: 'SIP Completed' },
    { value: 'sip_stopped', label: 'SIP Stopped' },
    { value: 'redeemed', label: 'Redeemed' },
    { value: 'switched', label: 'Switched Fund' },
    { value: 'other', label: 'Other' },
  ],
  fixed_deposit: [
    { value: 'matured', label: 'Matured' },
    { value: 'redeemed', label: 'Premature Withdrawal' },
    { value: 'auto_renewed', label: 'Auto-Renewed' },
    { value: 'other', label: 'Other' },
  ],
  recurring_deposit: [
    { value: 'matured', label: 'Matured' },
    { value: 'redeemed', label: 'Premature Closure' },
    { value: 'other', label: 'Other' },
  ],
  ppf: [
    { value: 'matured', label: 'Matured' },
    { value: 'redeemed', label: 'Withdrawal' },
    { value: 'other', label: 'Other' },
  ],
  epf: [
    { value: 'matured', label: 'Matured' },
    { value: 'redeemed', label: 'Withdrawal' },
    { value: 'transferred', label: 'Transferred' },
    { value: 'other', label: 'Other' },
  ],
  nps: [
    { value: 'matured', label: 'Matured' },
    { value: 'redeemed', label: 'Withdrawal' },
    { value: 'other', label: 'Other' },
  ],
  ssy: [
    { value: 'matured', label: 'Matured' },
    { value: 'redeemed', label: 'Withdrawal' },
    { value: 'other', label: 'Other' },
  ],
  scss: [
    { value: 'matured', label: 'Matured' },
    { value: 'redeemed', label: 'Premature Closure' },
    { value: 'other', label: 'Other' },
  ],
  nsc: [
    { value: 'matured', label: 'Matured' },
    { value: 'redeemed', label: 'Encashed' },
    { value: 'other', label: 'Other' },
  ],
  kvp: [
    { value: 'matured', label: 'Matured' },
    { value: 'redeemed', label: 'Encashed' },
    { value: 'other', label: 'Other' },
  ],
  sgb: [
    { value: 'matured', label: 'Matured' },
    { value: 'sold', label: 'Sold on Exchange' },
    { value: 'redeemed', label: 'Premature Redemption' },
    { value: 'other', label: 'Other' },
  ],
  digital_gold: [
    { value: 'sold', label: 'Sold' },
    { value: 'converted', label: 'Converted to Physical' },
    { value: 'other', label: 'Other' },
  ],
  real_estate: [
    { value: 'sold', label: 'Sold' },
    { value: 'transferred', label: 'Transferred/Gifted' },
    { value: 'other', label: 'Other' },
  ],
  ulip: [
    { value: 'matured', label: 'Matured' },
    { value: 'surrendered', label: 'Surrendered' },
    { value: 'other', label: 'Other' },
  ],
  corporate_bond: [
    { value: 'matured', label: 'Matured' },
    { value: 'sold', label: 'Sold' },
    { value: 'default', label: 'Default' },
    { value: 'other', label: 'Other' },
  ],
  govt_bond: [
    { value: 'matured', label: 'Matured' },
    { value: 'sold', label: 'Sold' },
    { value: 'other', label: 'Other' },
  ],
  reit: [
    { value: 'sold', label: 'Sold' },
    { value: 'delisted', label: 'Delisted' },
    { value: 'transferred', label: 'Transferred' },
    { value: 'other', label: 'Other' },
  ],
  invit: [
    { value: 'sold', label: 'Sold' },
    { value: 'delisted', label: 'Delisted' },
    { value: 'transferred', label: 'Transferred' },
    { value: 'other', label: 'Other' },
  ],
  p2p_lending: [
    { value: 'matured', label: 'Fully Repaid' },
    { value: 'default', label: 'Defaulted' },
    { value: 'other', label: 'Other' },
  ],
  crypto: [
    { value: 'sold', label: 'Sold' },
    { value: 'transferred', label: 'Transferred' },
    { value: 'lost_access', label: 'Lost Access' },
    { value: 'converted', label: 'Converted' },
    { value: 'other', label: 'Other' },
  ],
}
