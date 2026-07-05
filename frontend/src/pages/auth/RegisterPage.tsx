import { useEffect, useState } from 'react'
import { Link, useNavigate } from 'react-router'
import { ArrowLeft } from 'lucide-react'

import { AuthSplitLayout } from '@/components/auth/AuthSplitLayout.tsx'
import { useAuth } from '@/contexts/AuthContext.tsx'
import { authApi } from '@/lib/api/endpoints/auth.ts'
import { OTPInput } from '@/components/auth/OTPInput.tsx'
import { PasswordStrengthIndicator } from '@/components/auth/PasswordStrengthIndicator.tsx'

type Step = 'details' | 'verify' | 'password'

const OTP_RESEND_COOLDOWN_SECONDS = 30

type ErrorState =
  | { kind: 'plain'; message: string }
  | { kind: 'duplicate'; message: string; email: string }
  | null

function pickErrorMessage(err: unknown, fallback: string): string {
  const e = err as { response?: { status?: number; data?: { detail?: string; code?: string; [key: string]: unknown } } }
  const detail = e?.response?.data?.detail
  if (typeof detail === 'string' && detail) return detail
  if (e?.response?.status === 429) return 'Too many requests. Please wait a few minutes and try again.'
  return fallback
}

export function RegisterPage() {
  const { completeSignup } = useAuth()
  const navigate = useNavigate()

  const [step, setStep] = useState<Step>('details')
  const [error, setError] = useState<ErrorState>(null)
  const [loading, setLoading] = useState(false)
  const [resendCooldown, setResendCooldown] = useState(0)

  // Step 1: details
  const [details, setDetails] = useState({ first_name: '', last_name: '', email: '' })

  // Step 2: OTP
  const [otp, setOtp] = useState('')
  const [verificationToken, setVerificationToken] = useState('')

  // Step 3: password
  const [password, setPassword] = useState('')
  const [passwordConfirm, setPasswordConfirm] = useState('')

  // Tick the resend cooldown down once a second
  useEffect(() => {
    if (resendCooldown <= 0) return
    const id = window.setInterval(() => setResendCooldown((s) => Math.max(0, s - 1)), 1000)
    return () => window.clearInterval(id)
  }, [resendCooldown])

  // ----------------------------------------------------------- step 1
  const submitDetails = async (e: React.FormEvent) => {
    e.preventDefault()
    setError(null)
    if (!details.first_name.trim() || !details.last_name.trim() || !details.email.trim()) {
      setError({ kind: 'plain', message: 'Please fill in all fields.' })
      return
    }
    setLoading(true)
    const submittedEmail = details.email.trim().toLowerCase()
    try {
      await authApi.signupStart({
        first_name: details.first_name.trim(),
        last_name: details.last_name.trim(),
        email: submittedEmail,
      })
      setOtp('')
      setStep('verify')
      setResendCooldown(OTP_RESEND_COOLDOWN_SECONDS)
    } catch (err) {
      const status = (err as { response?: { status?: number } }).response?.status
      if (status === 409) {
        setError({
          kind: 'duplicate',
          email: submittedEmail,
          message: 'An account with this email already exists.',
        })
      } else {
        setError({
          kind: 'plain',
          message: pickErrorMessage(err, 'Could not send verification code. Please try again.'),
        })
      }
    } finally {
      setLoading(false)
    }
  }

  // ----------------------------------------------------------- step 2
  const submitOtp = async (codeOverride?: string) => {
    const code = (codeOverride ?? otp).trim()
    if (code.length !== 6) {
      setError({ kind: 'plain', message: 'Please enter the 6-digit code.' })
      return
    }
    setError(null)
    setLoading(true)
    try {
      const { verification_token } = await authApi.signupVerify({
        email: details.email.trim().toLowerCase(),
        otp: code,
      })
      setVerificationToken(verification_token)
      setStep('password')
    } catch (err) {
      setError({
        kind: 'plain',
        message: pickErrorMessage(err, 'Could not verify the code. Please try again.'),
      })
    } finally {
      setLoading(false)
    }
  }

  const handleOtpSubmit = (e: React.FormEvent) => {
    e.preventDefault()
    void submitOtp()
  }

  const resendOtp = async () => {
    if (resendCooldown > 0 || loading) return
    setError(null)
    setLoading(true)
    try {
      await authApi.signupStart({
        first_name: details.first_name.trim(),
        last_name: details.last_name.trim(),
        email: details.email.trim().toLowerCase(),
      })
      setOtp('')
      setResendCooldown(OTP_RESEND_COOLDOWN_SECONDS)
    } catch (err) {
      setError({
        kind: 'plain',
        message: pickErrorMessage(err, 'Could not resend the code.'),
      })
    } finally {
      setLoading(false)
    }
  }

  // ----------------------------------------------------------- step 3
  const submitPassword = async (e: React.FormEvent) => {
    e.preventDefault()
    setError(null)
    if (password !== passwordConfirm) {
      setError({ kind: 'plain', message: 'Passwords do not match.' })
      return
    }
    if (password.length < 10) {
      setError({ kind: 'plain', message: 'Password must be at least 10 characters long.' })
      return
    }
    setLoading(true)
    try {
      await completeSignup({
        verification_token: verificationToken,
        password,
        password_confirm: passwordConfirm,
      })
      navigate('/dashboard', { replace: true })
    } catch (err) {
      const status = (err as { response?: { status?: number } }).response?.status
      const message =
        status === 400
          ? pickErrorMessage(err, 'Password does not meet requirements.')
          : pickErrorMessage(err, 'Could not finish creating your account. Please try again.')
      setError({ kind: 'plain', message })
    } finally {
      setLoading(false)
    }
  }

  // ----------------------------------------------------------- header
  const stepNumber = step === 'details' ? 1 : step === 'verify' ? 2 : 3
  const stepTitle =
    step === 'details'
      ? 'Create your account'
      : step === 'verify'
        ? 'Check your inbox'
        : 'Set a password'
  const stepHint =
    step === 'details'
      ? "We'll send a verification code to your email."
      : step === 'verify'
        ? `We sent a 6-digit code to ${details.email}.`
        : 'Almost done — choose a password to finish.'

  return (
    <AuthSplitLayout>
      <div className="mb-6 text-center lg:text-left">
        <h1 className="text-2xl font-bold text-gray-900">{stepTitle}</h1>
        <p className="mt-1 text-sm text-gray-500">{stepHint}</p>
      </div>

      {/* Step indicator */}
      <div className="mb-6 flex items-center justify-center gap-2">
        {[1, 2, 3].map((n) => (
          <div
            key={n}
            className={
              'h-1.5 w-12 rounded-full transition-colors ' +
              (n <= stepNumber ? 'bg-primary-500' : 'bg-gray-200')
            }
            aria-hidden
          />
        ))}
      </div>

      <div className="card">
        {error?.kind === 'plain' && (
          <div className="mb-4 rounded-lg bg-danger-50 px-4 py-3 text-sm text-danger-700">
            {error.message}
          </div>
        )}

        {error?.kind === 'duplicate' && (
          <div className="mb-4 rounded-lg border border-danger-200 bg-danger-50 px-4 py-3 text-sm">
            <p className="font-medium text-danger-700">{error.message}</p>
            <p className="mt-1 text-danger-600">
              Try signing in instead, or reset your password if you forgot it.
            </p>
            <div className="mt-3 flex flex-wrap gap-2">
              <Link
                to="/login"
                state={{ email: error.email }}
                className="inline-flex items-center justify-center rounded-lg bg-primary-500 px-3 py-1.5 text-xs font-medium text-white hover:bg-primary-600"
              >
                Sign in
              </Link>
              <Link
                to={`/forgot-password?email=${encodeURIComponent(error.email)}`}
                className="inline-flex items-center justify-center rounded-lg border border-gray-300 bg-white px-3 py-1.5 text-xs font-medium text-gray-700 hover:bg-gray-50"
              >
                Reset password
              </Link>
            </div>
          </div>
        )}

        {step === 'details' && (
          <form onSubmit={submitDetails} className="space-y-4">
            <div className="grid grid-cols-2 gap-3">
              <div>
                <label htmlFor="first_name" className="mb-1 block text-sm font-medium text-gray-700">
                  First Name
                </label>
                <input
                  id="first_name"
                  name="first_name"
                  required
                  value={details.first_name}
                  onChange={(e) => setDetails((p) => ({ ...p, first_name: e.target.value }))}
                  className="w-full rounded-lg border border-gray-300 px-3 py-2 text-sm focus:border-primary-500 focus:outline-none focus:ring-1 focus:ring-primary-500"
                />
              </div>
              <div>
                <label htmlFor="last_name" className="mb-1 block text-sm font-medium text-gray-700">
                  Last Name
                </label>
                <input
                  id="last_name"
                  name="last_name"
                  required
                  value={details.last_name}
                  onChange={(e) => setDetails((p) => ({ ...p, last_name: e.target.value }))}
                  className="w-full rounded-lg border border-gray-300 px-3 py-2 text-sm focus:border-primary-500 focus:outline-none focus:ring-1 focus:ring-primary-500"
                />
              </div>
            </div>

            <div>
              <label htmlFor="email" className="mb-1 block text-sm font-medium text-gray-700">
                Email
              </label>
              <input
                id="email"
                name="email"
                type="email"
                required
                autoComplete="email"
                value={details.email}
                onChange={(e) => setDetails((p) => ({ ...p, email: e.target.value }))}
                className="w-full rounded-lg border border-gray-300 px-3 py-2 text-sm focus:border-primary-500 focus:outline-none focus:ring-1 focus:ring-primary-500"
              />
            </div>

            <button
              type="submit"
              disabled={loading}
              className="w-full rounded-lg bg-primary-500 px-4 py-2.5 text-sm font-medium text-white hover:bg-primary-600 disabled:opacity-50 transition-colors"
            >
              {loading ? 'Sending code...' : 'Send verification code'}
            </button>
          </form>
        )}

        {step === 'verify' && (
          <form onSubmit={handleOtpSubmit} className="space-y-5">
            <OTPInput
              value={otp}
              onChange={setOtp}
              onComplete={(code) => void submitOtp(code)}
              autoFocus
              disabled={loading}
              error={!!error}
            />

            <button
              type="submit"
              disabled={loading || otp.length !== 6}
              className="w-full rounded-lg bg-primary-500 px-4 py-2.5 text-sm font-medium text-white hover:bg-primary-600 disabled:opacity-50 transition-colors"
            >
              {loading ? 'Verifying...' : 'Verify code'}
            </button>

            <div className="flex items-center justify-between text-sm">
              <button
                type="button"
                onClick={() => {
                  setError(null)
                  setOtp('')
                  setStep('details')
                }}
                className="inline-flex items-center gap-1 text-gray-500 hover:text-gray-700"
              >
                <ArrowLeft className="h-4 w-4" />
                Change email
              </button>
              <button
                type="button"
                onClick={() => void resendOtp()}
                disabled={resendCooldown > 0 || loading}
                className="font-medium text-primary-500 hover:text-primary-600 disabled:cursor-not-allowed disabled:text-gray-400"
              >
                {resendCooldown > 0 ? `Resend in ${resendCooldown}s` : 'Resend code'}
              </button>
            </div>
          </form>
        )}

        {step === 'password' && (
          <form onSubmit={submitPassword} className="space-y-4">
            <div>
              <label htmlFor="password" className="mb-1 block text-sm font-medium text-gray-700">
                Password
              </label>
              <input
                id="password"
                name="password"
                type="password"
                required
                autoComplete="new-password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                className="w-full rounded-lg border border-gray-300 px-3 py-2 text-sm focus:border-primary-500 focus:outline-none focus:ring-1 focus:ring-primary-500"
                minLength={10}
              />
              <PasswordStrengthIndicator password={password} />
            </div>

            <div>
              <label htmlFor="password_confirm" className="mb-1 block text-sm font-medium text-gray-700">
                Confirm Password
              </label>
              <input
                id="password_confirm"
                name="password_confirm"
                type="password"
                required
                autoComplete="new-password"
                value={passwordConfirm}
                onChange={(e) => setPasswordConfirm(e.target.value)}
                className="w-full rounded-lg border border-gray-300 px-3 py-2 text-sm focus:border-primary-500 focus:outline-none focus:ring-1 focus:ring-primary-500"
                minLength={10}
              />
            </div>

            <button
              type="submit"
              disabled={loading}
              className="w-full rounded-lg bg-primary-500 px-4 py-2.5 text-sm font-medium text-white hover:bg-primary-600 disabled:opacity-50 transition-colors"
            >
              {loading ? 'Creating account...' : 'Create account'}
            </button>
          </form>
        )}

        <p className="mt-4 text-center text-sm text-gray-500">
          Already have an account?{' '}
          <Link to="/login" className="font-medium text-primary-500 hover:text-primary-600">
            Sign in
          </Link>
        </p>
      </div>
    </AuthSplitLayout>
  )
}
