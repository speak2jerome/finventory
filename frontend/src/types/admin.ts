import type { UUID } from './common.ts'
import type { User } from './auth-extended.ts'

export interface PlatformStats {
  total_users: number
  active_users: number
  total_transactions: number
  total_accounts: number
  total_recurring_rules: number
  total_investments: number
  total_liabilities: number
}

export interface AdminUser extends User {
  accounts_count: number
  transactions_count: number
  is_active: boolean
  must_change_password?: boolean
  user_group?: { id: string; name: string; slug: string } | null
}

export interface FeaturePermission {
  id: string
  code: string
  name: string
  description: string
  category: string
  is_active: boolean
}

export interface UserGroup {
  id: string
  name: string
  slug: string
  description: string
  features: FeaturePermission[]
  is_default: boolean
  priority: number
  users_count: number
  created_at: string
}

export interface UserSession {
  id: string
  device_info: string
  ip_address: string | null
  last_active: string
  is_active: boolean
  created_at: string
}

export interface AuditLog {
  id: UUID
  user: UUID
  user_email?: string
  action: string
  entity_type: string
  entity_id: string
  changes: Record<string, unknown>
  ip_address: string
  user_agent: string
  created_at: string
}
