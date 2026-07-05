export interface LoginRequest {
  email: string
  password: string
}

export interface LoginResponse {
  access: string
  refresh: string
  user: UserBasic
}

// 3-step signup with email OTP verification.
//
// Step 1: POST /auth/signup/start/   {email, first_name, last_name}
// Step 2: POST /auth/signup/verify/  {email, otp}              -> verification_token
// Step 3: POST /auth/signup/complete/ {verification_token, password, password_confirm}
//         -> {user, tokens} (user is then signed in)

export interface SignupStartRequest {
  email: string
  first_name: string
  last_name: string
}

export interface SignupStartResponse {
  detail: string
  ttl_minutes: number
}

export interface SignupVerifyRequest {
  email: string
  otp: string
}

export interface SignupVerifyResponse {
  verification_token: string
}

export interface SignupCompleteRequest {
  verification_token: string
  password: string
  password_confirm: string
}

export interface SignupCompleteResponse {
  user: UserBasic
  tokens: { access: string; refresh: string }
}

// Self-service password reset (forgot-password) flow
export interface PasswordResetRequest {
  email: string
}

export interface PasswordResetConfirmRequest {
  token: string
  new_password: string
  new_password_confirm: string
}

export interface TokenRefreshRequest {
  refresh: string
}

export interface TokenRefreshResponse {
  access: string
}

export interface UserBasic {
  id: string
  email: string
  first_name: string
  last_name: string
  role: string
  user_group?: { id: string; name: string; slug: string } | null
  must_change_password?: boolean
  terms_accepted?: boolean
  features?: string[]
}

// Terms of Service / EULA acceptance
export interface CurrentTermsResponse {
  version: string
  effective_date: string
  title: string
  content_markdown: string
}

export interface AcceptTermsRequest {
  version: string
}

export interface AcceptTermsResponse {
  detail: string
  user: UserBasic
}
