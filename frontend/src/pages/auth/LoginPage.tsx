import { useState } from 'react'
import { Link, useLocation, useNavigate } from 'react-router'
import { AlertCircle, Lock, Monitor, ShieldAlert } from 'lucide-react'

import { AuthSplitLayout } from '@/components/auth/AuthSplitLayout.tsx'
import { Button } from '@/components/ui/Button.tsx'
import { Modal } from '@/components/ui/Modal.tsx'
import { useAuth } from '@/contexts/AuthContext.tsx'

/**
 * Accept only same-origin absolute paths. Rejects protocol-qualified URLs
 * ("http://evil.com"), protocol-relative URLs ("//evil.com"), and any
 * non-string input. Used to prevent open-redirect attacks via location.state.
 */
function safeInternalPath(path: unknown): string {
  if (typeof path !== 'string') return '/dashboard'
  if (!path.startsWith('/')) return '/dashboard'
  if (path.startsWith('//')) return '/dashboard'
  if (path.includes('://') || path.includes('\\')) return '/dashboard'
  return path
}

type ErrorState =
  | { kind: 'invalid'; message: string; remaining?: number }
  | { kind: 'locked'; message: string }
  | { kind: 'plain'; message: string }
  | null

interface SessionLimitInfo {
  detail: string
  active_sessions: number
  max_sessions: number
  oldest_device: string
  oldest_ip: string
}

export function LoginPage() {
  const { login } = useAuth()
  const navigate = useNavigate()
  const location = useLocation()
  const from = safeInternalPath(
    (location.state as { from?: { pathname: string } })?.from?.pathname,
  )

  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState<ErrorState>(null)
  const [loading, setLoading] = useState(false)
  const [sessionLimit, setSessionLimit] = useState<SessionLimitInfo | null>(null)

  const submitLogin = async (confirmEvict: boolean) => {
    setError(null)
    setLoading(true)
    try {
      await login({ email, password }, { confirmSessionEvict: confirmEvict })
      setSessionLimit(null)
      navigate(from, { replace: true })
    } catch (err) {
      const e = err as {
        response?: {
          status?: number
          data?: {
            detail?: string
            code?: string
            remaining_attempts?: number
            active_sessions?: number
            max_sessions?: number
            oldest_device?: string
            oldest_ip?: string
          }
        }
      }
      const status = e?.response?.status
      const data = e?.response?.data

      if (status === 409 && data?.code === 'session_limit_exceeded') {
        setSessionLimit({
          detail: data.detail || 'Session limit exceeded.',
          active_sessions: data.active_sessions ?? 2,
          max_sessions: data.max_sessions ?? 2,
          oldest_device: data.oldest_device || 'Unknown device',
          oldest_ip: data.oldest_ip || '',
        })
      } else if (status === 403 && data?.code === 'account_locked') {
        setError({
          kind: 'locked',
          message:
            data.detail ||
            'Your account has been locked for security. Reset your password to unlock.',
        })
      } else if (status === 401 && data?.code === 'invalid_credentials') {
        setError({
          kind: 'invalid',
          message: data.detail || 'Incorrect email or password.',
          remaining: data.remaining_attempts,
        })
      } else if (status === 401) {
        setError({
          kind: 'invalid',
          message: 'Incorrect email or password.',
        })
      } else if (status === 429) {
        setError({
          kind: 'plain',
          message: 'Too many sign-in attempts. Please wait a few minutes and try again.',
        })
      } else {
        setError({
          kind: 'plain',
          message: 'Unable to sign in. Please try again later.',
        })
      }
    } finally {
      setLoading(false)
    }
  }

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault()
    void submitLogin(false)
  }

  return (
    <AuthSplitLayout>
      <div className="space-y-6">
        {/* The mobile-only brand fallback that used to live here was
            removed when AuthSplitLayout's marketing panel was made
            visible on mobile — having two F badges stacked looked
            redundant. */}
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Welcome back</h1>
          <p className="mt-1 text-sm text-gray-500">
            Sign in to your Finventory account.
          </p>
        </div>

        {/* Error / lockout banner */}
        {error?.kind === 'invalid' && (
          <div className="flex items-start gap-3 rounded-xl border border-danger-200 bg-danger-50 px-4 py-3 text-sm">
            <AlertCircle className="mt-0.5 h-5 w-5 shrink-0 text-danger-600" />
            <div>
              <p className="font-medium text-danger-800">{error.message}</p>
              {typeof error.remaining === 'number' && error.remaining > 0 && (
                <p className="mt-1 text-xs text-danger-700">
                  After {error.remaining} more attempt
                  {error.remaining !== 1 ? 's' : ''}, your account will be locked for security.
                </p>
              )}
            </div>
          </div>
        )}
        {error?.kind === 'locked' && (
          <div className="rounded-xl border border-danger-300 bg-danger-50 px-4 py-3">
            <div className="flex items-start gap-3">
              <Lock className="mt-0.5 h-5 w-5 shrink-0 text-danger-600" />
              <div className="flex-1">
                <p className="text-sm font-semibold text-danger-900">Account locked</p>
                <p className="mt-1 text-sm text-danger-700">{error.message}</p>
                <Link
                  to="/forgot-password"
                  state={{ email }}
                  className="mt-3 inline-flex items-center gap-1.5 rounded-lg bg-danger-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-danger-700"
                >
                  Reset password to unlock
                </Link>
              </div>
            </div>
          </div>
        )}
        {error?.kind === 'plain' && (
          <div className="rounded-xl border border-danger-200 bg-danger-50 px-4 py-3 text-sm text-danger-700">
            {error.message}
          </div>
        )}

        <form onSubmit={handleSubmit} className="space-y-4">
          <div>
            <label htmlFor="email" className="mb-1 block text-sm font-medium text-gray-700">
              Email
            </label>
            <input
              id="email"
              type="email"
              required
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              className="h-11 w-full rounded-lg border border-gray-300 px-3 text-sm focus:border-primary-500 focus:outline-none focus:ring-2 focus:ring-primary-100"
              placeholder="you@example.com"
              autoComplete="email"
            />
          </div>

          <div>
            <div className="mb-1 flex items-center justify-between">
              <label htmlFor="password" className="block text-sm font-medium text-gray-700">
                Password
              </label>
              <Link
                to="/forgot-password"
                state={{ email }}
                className="text-xs font-medium text-primary-600 hover:text-primary-700"
              >
                Forgot password?
              </Link>
            </div>
            <input
              id="password"
              type="password"
              required
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              className="h-11 w-full rounded-lg border border-gray-300 px-3 text-sm focus:border-primary-500 focus:outline-none focus:ring-2 focus:ring-primary-100"
              placeholder="Enter your password"
              autoComplete="current-password"
            />
          </div>

          <Button type="submit" className="h-11 w-full" loading={loading}>
            Sign in
          </Button>
        </form>

        <p className="text-center text-sm text-gray-500">
          Don't have an account?{' '}
          <Link to="/register" className="font-medium text-primary-600 hover:text-primary-700">
            Create one
          </Link>
        </p>
      </div>

      {/* Session-limit confirmation modal */}
      <Modal
        open={!!sessionLimit}
        onOpenChange={(open) => {
          if (!open) setSessionLimit(null)
        }}
        title="You're already signed in elsewhere"
        description={sessionLimit?.detail}
      >
        {sessionLimit && (
          <div className="space-y-4">
            <div className="rounded-lg border border-amber-200 bg-amber-50 p-4">
              <div className="flex items-start gap-3">
                <ShieldAlert className="mt-0.5 h-5 w-5 shrink-0 text-amber-600" />
                <div className="text-sm text-amber-900">
                  <p className="font-medium">Session limit reached</p>
                  <p className="mt-1 text-amber-700">
                    Finventory allows up to <strong>{sessionLimit.max_sessions}</strong> active
                    sessions per account. You currently have{' '}
                    <strong>{sessionLimit.active_sessions}</strong>. Continuing will sign out
                    your oldest session below.
                  </p>
                </div>
              </div>
            </div>

            <div className="rounded-lg border border-gray-200 bg-gray-50 px-4 py-3">
              <p className="mb-2 text-xs font-semibold uppercase tracking-wider text-gray-500">
                Will be signed out
              </p>
              <div className="flex items-start gap-2 text-sm text-gray-700">
                <Monitor className="mt-0.5 h-4 w-4 shrink-0 text-gray-400" />
                <div className="min-w-0 flex-1">
                  <p className="break-words font-mono text-xs">
                    {sessionLimit.oldest_device}
                  </p>
                  {sessionLimit.oldest_ip && (
                    <p className="mt-0.5 text-xs text-gray-500">
                      IP: {sessionLimit.oldest_ip}
                    </p>
                  )}
                </div>
              </div>
            </div>

            <div className="flex justify-end gap-2">
              <Button
                variant="outline"
                onClick={() => setSessionLimit(null)}
                disabled={loading}
              >
                Cancel
              </Button>
              <Button
                onClick={() => void submitLogin(true)}
                loading={loading}
              >
                Sign out oldest & continue
              </Button>
            </div>
          </div>
        )}
      </Modal>
    </AuthSplitLayout>
  )
}
