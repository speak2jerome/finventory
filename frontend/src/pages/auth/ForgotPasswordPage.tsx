import { useEffect, useState } from 'react'
import { Link, useSearchParams } from 'react-router'

import { AuthSplitLayout } from '@/components/auth/AuthSplitLayout.tsx'
import { authApi } from '@/lib/api/endpoints/auth.ts'

// Must match `PASSWORD_RESET_TOKEN_TTL_MINUTES` in backend settings.
// Bump both together if you change one.
const PASSWORD_RESET_TTL_MINUTES = 15

export function ForgotPasswordPage() {
  const [searchParams] = useSearchParams()
  const [email, setEmail] = useState(searchParams.get('email') ?? '')
  const [submitted, setSubmitted] = useState(false)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  // If the email arrives via query param, prefill it.
  useEffect(() => {
    const fromQuery = searchParams.get('email')
    if (fromQuery && !email) setEmail(fromQuery)
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [searchParams])

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setError('')
    if (!email.trim()) {
      setError('Please enter your email address.')
      return
    }
    setLoading(true)
    try {
      // The backend always returns 200 with a generic message — even
      // if the email is not registered — to avoid email enumeration.
      await authApi.requestPasswordReset({ email: email.trim().toLowerCase() })
      setSubmitted(true)
    } catch (err) {
      const status = (err as { response?: { status?: number } }).response?.status
      if (status === 429) {
        setError('Too many requests. Please wait a few minutes and try again.')
      } else {
        setError('Could not submit your request. Please try again later.')
      }
    } finally {
      setLoading(false)
    }
  }

  return (
    <AuthSplitLayout>
      <div className="mb-6 text-center lg:text-left">
        <h1 className="text-2xl font-bold text-gray-900">
          {submitted ? 'Check your inbox' : 'Reset your password'}
        </h1>
        <p className="mt-1 text-sm text-gray-500">
          {submitted
            ? 'We just sent you a password reset link if an account exists for that email.'
            : "Enter your email and we'll send you a link to set a new password."}
        </p>
      </div>

      <div className="card">
        {submitted ? (
          <div className="space-y-4">
            <div className="rounded-lg bg-success-50 px-4 py-3 text-sm text-success-700">
              If an account exists for <strong>{email}</strong>, a password reset link has been
              sent. Check your inbox and follow the link to choose a new password. The link
              expires in {PASSWORD_RESET_TTL_MINUTES} minutes.
            </div>
            <Link
              to="/login"
              className="block w-full rounded-lg bg-primary-500 px-4 py-2.5 text-center text-sm font-medium text-white hover:bg-primary-600 transition-colors"
            >
              Back to sign in
            </Link>
          </div>
        ) : (
          <form onSubmit={handleSubmit} className="space-y-4">
            {error && (
              <div className="rounded-lg bg-danger-50 px-4 py-3 text-sm text-danger-700">{error}</div>
            )}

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
                autoFocus
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                className="w-full rounded-lg border border-gray-300 px-3 py-2 text-sm focus:border-primary-500 focus:outline-none focus:ring-1 focus:ring-primary-500"
              />
            </div>

            <button
              type="submit"
              disabled={loading}
              className="w-full rounded-lg bg-primary-500 px-4 py-2.5 text-sm font-medium text-white hover:bg-primary-600 disabled:opacity-50 transition-colors"
            >
              {loading ? 'Sending...' : 'Send reset link'}
            </button>
          </form>
        )}

        <p className="mt-4 text-center text-sm text-gray-500">
          Remembered your password?{' '}
          <Link to="/login" className="font-medium text-primary-500 hover:text-primary-600">
            Sign in
          </Link>
        </p>
      </div>
    </AuthSplitLayout>
  )
}
