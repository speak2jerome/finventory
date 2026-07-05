import { useEffect, useRef, useState } from 'react'
import { useNavigate } from 'react-router'

import { MarkdownLegal } from '@/components/legal/MarkdownLegal.tsx'
import { useAuth } from '@/contexts/AuthContext.tsx'
import { authApi } from '@/lib/api/endpoints/auth.ts'
import type { CurrentTermsResponse } from '@/types/auth.ts'

/**
 * One-time Terms of Service / EULA acceptance page.
 *
 * Reachable only by authenticated users who have not yet accepted the
 * current Terms version. The ProtectedRoute redirects unaccepted users
 * here, so this page is the gate between successful sign-in and the
 * dashboard.
 *
 * UX rules enforced here:
 *   - Accept button is disabled until the user explicitly ticks the
 *     "I have read and accept" checkbox.
 *   - Refusing to accept logs the user out and sends them to login.
 *   - On successful acceptance, the auth context is refreshed (so the
 *     `terms_accepted` flag flips to true) and the user is sent to the
 *     dashboard.
 */
export function AcceptTermsPage() {
  const { user, refreshProfile, logout } = useAuth()
  const navigate = useNavigate()

  const [terms, setTerms] = useState<CurrentTermsResponse | null>(null)
  const [agreed, setAgreed] = useState(false)
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)
  const [submitting, setSubmitting] = useState(false)
  const fetchedFor = useRef<string | null>(null)

  // Fetch the current Terms once when the page mounts.
  useEffect(() => {
    if (fetchedFor.current === 'fetched') return
    fetchedFor.current = 'fetched'
    setLoading(true)
    authApi
      .getCurrentTerms()
      .then((data) => setTerms(data))
      .catch(() => setError('Could not load the Terms of Service. Please refresh.'))
      .finally(() => setLoading(false))
  }, [])

  const handleAccept = async () => {
    if (!terms) return
    if (!agreed) {
      setError('Please tick the box to confirm you have read and agree to the Terms.')
      return
    }
    setError('')
    setSubmitting(true)
    try {
      await authApi.acceptTerms({ version: terms.version })
      // Refresh the local user record so the route guard sees
      // terms_accepted: true and lets us through to /dashboard.
      await refreshProfile()
      navigate('/dashboard', { replace: true })
    } catch (err) {
      const e = err as { response?: { data?: { detail?: string } } }
      setError(
        e?.response?.data?.detail ||
          'Could not record your acceptance. Please try again in a moment.'
      )
    } finally {
      setSubmitting(false)
    }
  }

  const handleDecline = async () => {
    // Declining = log out. The user can come back later, but they
    // can't reach the rest of the app without accepting.
    await logout()
    navigate('/login', { replace: true })
  }

  return (
    // Outer flex wrapper centers the terms card horizontally on
    // every viewport. PublicLayout is just a thin min-h-screen
    // container with no centering of its own, so each public page
    // is responsible for its own layout. ``items-start`` (rather
    // than ``items-center``) lets long terms content scroll
    // naturally instead of being clipped above the viewport top.
    <div className="flex min-h-screen items-start justify-center px-4 py-8 sm:py-12">
      <div className="w-full max-w-3xl">
        <div className="mb-6 text-center">
          <div className="mx-auto mb-4 flex h-14 w-14 items-center justify-center rounded-2xl bg-accent-500 text-white text-2xl font-bold">
            F
          </div>
          <h1 className="text-2xl font-bold text-gray-900">One last step</h1>
          <p className="mt-1 text-sm text-gray-500">
            {user?.first_name
              ? `Hi ${user.first_name}, before you can use Finventory please review and accept our Terms of Service and Privacy Policy.`
              : 'Before you can use Finventory please review and accept our Terms of Service and Privacy Policy.'}
          </p>
          <p className="mt-1 text-xs uppercase tracking-wider text-gray-400">
            Finventory <span className="text-gray-300">·</span> by ZynxTech
          </p>
        </div>

        <div className="card overflow-hidden p-0">
          {loading && (
            <div className="flex h-64 items-center justify-center">
              <div className="h-8 w-8 animate-spin rounded-full border-4 border-primary-500 border-t-transparent" />
            </div>
          )}

          {!loading && terms && (
            <>
              <div className="border-b border-gray-200 bg-gray-50 px-4 py-3 text-xs text-gray-500 sm:px-6">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <span>
                    <strong className="text-gray-700">Version:</strong> {terms.version}
                  </span>
                  <span>
                    <strong className="text-gray-700">Effective:</strong> {terms.effective_date}
                  </span>
                </div>
              </div>

              {/* Long, scrollable legal text */}
              <div
                className="max-h-[60vh] overflow-y-auto px-4 py-4 sm:px-6 sm:py-5"
                data-testid="terms-scroll"
              >
                <MarkdownLegal source={terms.content_markdown} />
              </div>

              <div className="border-t border-gray-200 bg-gray-50 px-4 py-4 space-y-3 sm:px-6">
                {error && (
                  <div className="rounded-lg bg-danger-50 px-4 py-3 text-sm text-danger-700">
                    {error}
                  </div>
                )}

                <label className="flex cursor-pointer items-start gap-3 text-sm text-gray-700">
                  <input
                    type="checkbox"
                    checked={agreed}
                    onChange={(e) => setAgreed(e.target.checked)}
                    className="mt-0.5 h-4 w-4 cursor-pointer rounded border-gray-300 text-primary-500 focus:ring-2 focus:ring-primary-200"
                  />
                  <span>
                    I have read, understood, and accept the{' '}
                    <strong>Terms of Service and Privacy Policy</strong> (version {terms.version}),
                    including the data-protection terms set out in Section 11.
                  </span>
                </label>

                <div className="flex flex-col-reverse gap-2 sm:flex-row sm:justify-end">
                  <button
                    type="button"
                    onClick={handleDecline}
                    disabled={submitting}
                    className="rounded-lg border border-gray-300 bg-white px-4 py-2 text-sm font-medium text-gray-700 hover:bg-gray-50 disabled:opacity-50"
                  >
                    Decline and sign out
                  </button>
                  <button
                    type="button"
                    onClick={handleAccept}
                    disabled={!agreed || submitting}
                    className="rounded-lg bg-primary-500 px-4 py-2 text-sm font-medium text-white hover:bg-primary-600 disabled:cursor-not-allowed disabled:opacity-50"
                  >
                    {submitting ? 'Recording acceptance...' : 'I Agree'}
                  </button>
                </div>
              </div>
            </>
          )}
        </div>
      </div>
    </div>
  )
}
