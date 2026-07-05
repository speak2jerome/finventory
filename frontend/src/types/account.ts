import type { UUID } from './common.ts'

export type AccountType =
  | 'savings'
  | 'checking'
  | 'credit_card'
  | 'cash'
  | 'investment'
  | 'loan'
  | 'wallet'
  | 'other'

export interface Account {
  id: UUID
  name: string
  account_type: AccountType
  currency: string
  balance: string
  initial_balance: string
  institution_name: string
  account_number_last4: string
  is_active: boolean
  created_at: string
  updated_at: string
}

export interface AccountCreateRequest {
  name: string
  account_type: AccountType
  currency?: string
  initial_balance?: string
  institution_name?: string
  account_number_last4?: string
}

export interface AccountUpdateRequest {
  name?: string
  account_type?: AccountType
  institution_name?: string
  account_number_last4?: string
  is_active?: boolean
}
