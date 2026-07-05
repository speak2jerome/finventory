import { useState } from 'react'
import { Link, useNavigate, useSearchParams } from 'react-router'

import { AuthSplitLayout } from '@/components/auth/AuthSplitLayout.tsx'
import { authApi } from '@/lib/api/endpoints/auth.ts'
import { PasswordStrengthIndicator } from '@/components/auth/PasswordStrengthIndicator.tsx'

export function ResetPasswordPage() {
  const [searchParams] = useSearchParams()
  const navigate = useNavigate()

  const tokenFromQuery = searchParams.get('token') ?? ''
  const [token, setToken] = useState(tokenFromQuery)
  const [password, setPassword] = useState('')
  const [passwordConfirm, setPasswordConfirm] = useState('')
  const [error, setError] = useState('')
  const [success, setSuccess] = useState(false)
  const [loading, setLoading] = useState(false)

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setError('')
    if (!token.trim()) {
      setError('Reset code is required.')
      return
    }
    if (password !== passwordConfirm) {
      setError('Passwords do not match.')
      return
    }
    if (password.length < 10) {
      setError('Password must be at least 10 characters long.')
      return
    }
    setLoading(true)
    try {
      await authApi.confirmPasswordReset({
        token: token.trim(),
        new_password: password,
        new_password_confirm: passwordConfirm,
      })
      setSuccess(true)
      // Bounce to login after a short pause so the user reads the message.
      window.setTimeout(() => navigate('/login', { replace: true }), 2500)
    } catch (err) {
      const e = err as { response?: { status?: number; data?: { detail?: string } } }
      const detail = e?.response?.data?.detail
      if (typeof detail === 'string' && detail) {
        setError(detail)
      } else if (e?.response?.status === 429) {
        setError('Too many requests. Please wait a few minutes and try again.')
      } else {
        setError('Could not reset your password. Please request a new link.')
      }
    } finally {
      setLoading(false)
    }
  }

  return (
    <AuthSplitLayout>
      <div className="mb-6 text-center lg:text-left">
        <h1 className="text-2xl font-bold text-gray-900">
          {success ? 'Password updated' : 'Choose a new password'}
        </h1>
        <p className="mt-1 text-sm text-gray-500">
          {success
            ? 'Redirecting you to sign in...'
            : 'Enter the code from your email and pick a new password.'}
        </p>
      </div>

      <div className="card">
        {success ? (
          <div className="space-y-4">
            <div className="rounded-lg bg-success-50 px-4 py-3 text-sm text-success-700">
              Your password has been reset. You can now sign in with your new password.
            </div>
            <Link
              to="/login"
              className="block w-full rounded-lg bg-primary-500 px-4 py-2.5 text-center text-sm font-medium text-white hover:bg-primary-600 transition-colors"
            >
              Sign in now
            </Link>
          </div>
        ) : (
          <form onSubmit={handleSubmit} className="space-y-4">
            {error && (
              <div className="rounded-lg bg-danger-50 px-4 py-3 text-sm text-danger-700">{error}</div>
            )}

            {/* Show the token field only when not pre-filled by the URL,
                so users who land here via the email link don't have to
                see (or worry about) the raw code. */}
            {!tokenFromQuery && (
              <div>
                <label htmlFor="token" className="mb-1 block text-sm font-medium text-gray-700">
                  Reset code
                </label>
                <input
                  id="token"
                  name="token"
                  type="text"
                  required
                  autoComplete="off"
                  value={token}
                  onChange={(e) => setToken(e.target.value)}
                  className="w-full rounded-lg border border-gray-300 px-3 py-2 text-sm focus:border-primary-500 focus:outline-none focus:ring-1 focus:ring-primary-500"
                />
              </div>
            )}

            <div>
              <label htmlFor="password" className="mb-1 block text-sm font-medium text-gray-700">
                New password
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
                Confirm password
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
              {loading ? 'Updating password...' : 'Update password'}
            </button>
          </form>
        )}

        <p className="mt-4 text-center text-sm text-gray-500">
          Need a new code?{' '}
          <Link to="/forgot-password" className="font-medium text-primary-500 hover:text-primary-600">
            Request another
          </Link>
        </p>
      </div>
    </AuthSplitLayout>
  )
}
