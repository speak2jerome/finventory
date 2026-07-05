import type { UUID } from './common.ts'

export type UserRole = 'standard_user' | 'admin'

export interface User {
  id: UUID
  email: string
  first_name: string
  last_name: string
  role: UserRole
  default_currency: string
  timezone: string
  onboarding_completed: boolean
  date_joined: string
  last_login: string | null
}

export interface UserProfile extends User {
  phone_number: string | null
  date_of_birth: string | null
  avatar_url: string | null
}

export interface ChangePasswordRequest {
  old_password: string
  new_password: string
}
