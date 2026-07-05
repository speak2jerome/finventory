import apiClient from '../client.ts'
import type {
  AcceptTermsRequest,
  AcceptTermsResponse,
  CurrentTermsResponse,
  LoginRequest,
  LoginResponse,
  PasswordResetConfirmRequest,
  PasswordResetRequest,
  SignupCompleteRequest,
  SignupCompleteResponse,
  SignupStartRequest,
  SignupStartResponse,
  SignupVerifyRequest,
  SignupVerifyResponse,
  TokenRefreshResponse,
} from '@/types/auth.ts'
import type { UserProfile, ChangePasswordRequest } from '@/types/auth-extended.ts'

export const authApi = {
  login: (data: LoginRequest) =>
    apiClient.post<LoginResponse>('/auth/login/', data).then((r) => r.data),

  // 3-step signup with email OTP verification
  signupStart: (data: SignupStartRequest) =>
    apiClient.post<SignupStartResponse>('/auth/signup/start/', data).then((r) => r.data),

  signupVerify: (data: SignupVerifyRequest) =>
    apiClient.post<SignupVerifyResponse>('/auth/signup/verify/', data).then((r) => r.data),

  signupComplete: (data: SignupCompleteRequest) =>
    apiClient.post<SignupCompleteResponse>('/auth/signup/complete/', data).then((r) => r.data),

  // Self-service password reset
  requestPasswordReset: (data: PasswordResetRequest) =>
    apiClient.post('/auth/password/reset/request/', data).then((r) => r.data),

  confirmPasswordReset: (data: PasswordResetConfirmRequest) =>
    apiClient.post('/auth/password/reset/confirm/', data).then((r) => r.data),

  // Terms of Service / EULA
  getCurrentTerms: () =>
    apiClient.get<CurrentTermsResponse>('/legal/terms/').then((r) => r.data),

  acceptTerms: (data: AcceptTermsRequest) =>
    apiClient.post<AcceptTermsResponse>('/legal/terms/accept/', data).then((r) => r.data),

  refreshToken: (refresh: string) =>
    apiClient.post<TokenRefreshResponse>('/auth/token/refresh/', { refresh }).then((r) => r.data),

  logout: (refresh: string) =>
    apiClient.post('/auth/logout/', { refresh }).then((r) => r.data),

  getProfile: () =>
    apiClient.get<UserProfile>('/users/me/').then((r) => r.data),

  updateProfile: (data: Partial<UserProfile>) =>
    apiClient.patch<UserProfile>('/users/me/', data).then((r) => r.data),

  changePassword: (data: ChangePasswordRequest) =>
    apiClient.post('/users/me/change-password/', data).then((r) => r.data),

  // OTP-based change password (new canonical flow for /settings)
  requestChangePasswordOTP: () =>
    apiClient
      .post<{ detail: string; ttl_minutes: number }>('/users/me/change-password/request-otp/')
      .then((r) => r.data),

  confirmChangePasswordOTP: (data: {
    otp: string
    new_password: string
    new_password_confirm: string
  }) =>
    apiClient
      .post<{ detail: string }>('/users/me/change-password/confirm/', data)
      .then((r) => r.data),

  getSessions: () =>
    apiClient.get('/users/me/sessions/').then((r) => r.data),

  logoutOtherSessions: () =>
    apiClient.post('/users/me/sessions/logout-others/').then((r) => r.data),

  getFeatures: () =>
    apiClient.get('/users/me/features/').then((r) => r.data),
}
