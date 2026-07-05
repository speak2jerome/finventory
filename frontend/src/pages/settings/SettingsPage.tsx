import { useState, useEffect } from 'react'
import { Button } from '@/components/ui/Button.tsx'
import { Input } from '@/components/ui/Input.tsx'
import { Card, CardHeader, CardTitle } from '@/components/ui/Card.tsx'
import { OTPInput } from '@/components/auth/OTPInput.tsx'
import { PasswordStrengthIndicator } from '@/components/auth/PasswordStrengthIndicator.tsx'
import { useAuth } from '@/contexts/AuthContext.tsx'
import { authApi } from '@/lib/api/endpoints/auth.ts'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { ArrowLeft, Clock, Globe, Lock, Mail, Monitor } from 'lucide-react'

type ChangePasswordStep = 'idle' | 'awaiting_otp' | 'success'

export function SettingsPage() {
  const { user, updateUser, logout } = useAuth()
  const queryClient = useQueryClient()

  const [profile, setProfile] = useState({
    first_name: '',
    last_name: '',
    email: '',
  })
  const [profileMsg, setProfileMsg] = useState('')
  const [profileLoading, setProfileLoading] = useState(false)

  // OTP-based password change wizard
  const [pwStep, setPwStep] = useState<ChangePasswordStep>('idle')
  const [pwOtp, setPwOtp] = useState('')
  const [pwNew, setPwNew] = useState('')
  const [pwNewConfirm, setPwNewConfirm] = useState('')
  const [pwMsg, setPwMsg] = useState('')
  const [pwError, setPwError] = useState('')
  const [pwLoading, setPwLoading] = useState(false)
  const [pwTtlMinutes, setPwTtlMinutes] = useState(10)

  useEffect(() => {
    if (user) {
      setProfile({
        first_name: user.first_name,
        last_name: user.last_name,
        email: user.email,
      })
    }
  }, [user])

  const { data: sessions } = useQuery({
    queryKey: ['user', 'sessions'],
    queryFn: () => authApi.getSessions(),
  })

  const logoutOthersMutation = useMutation({
    mutationFn: () => authApi.logoutOtherSessions(),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['user', 'sessions'] }),
  })

  const handleProfileUpdate = async (e: React.FormEvent) => {
    e.preventDefault()
    setProfileMsg('')
    setProfileLoading(true)
    try {
      const updated = await authApi.updateProfile({
        first_name: profile.first_name,
        last_name: profile.last_name,
      })
      updateUser({ ...user!, first_name: updated.first_name, last_name: updated.last_name })
      setProfileMsg('Profile updated successfully')
    } catch {
      setProfileMsg('Failed to update profile')
    } finally {
      setProfileLoading(false)
    }
  }

  const resetPwWizard = () => {
    setPwStep('idle')
    setPwOtp('')
    setPwNew('')
    setPwNewConfirm('')
    setPwError('')
    setPwMsg('')
  }

  const requestPasswordOTP = async () => {
    setPwError('')
    setPwMsg('')
    setPwLoading(true)
    try {
      const data = await authApi.requestChangePasswordOTP()
      setPwTtlMinutes(data.ttl_minutes ?? 10)
      setPwStep('awaiting_otp')
      setPwMsg(data.detail)
    } catch (err) {
      const e = err as { response?: { status?: number; data?: { detail?: string } } }
      if (e?.response?.status === 429) {
        setPwError('Too many requests. Please wait a few minutes and try again.')
      } else {
        setPwError(e?.response?.data?.detail || 'Could not send the verification code. Please try again.')
      }
    } finally {
      setPwLoading(false)
    }
  }

  const confirmPasswordOTP = async (e: React.FormEvent) => {
    e.preventDefault()
    setPwError('')
    if (pwOtp.length !== 6) {
      setPwError('Please enter the 6-digit code from your email.')
      return
    }
    if (pwNew !== pwNewConfirm) {
      setPwError('Passwords do not match.')
      return
    }
    if (pwNew.length < 10) {
      setPwError('Password must be at least 10 characters long.')
      return
    }
    setPwLoading(true)
    try {
      await authApi.confirmChangePasswordOTP({
        otp: pwOtp,
        new_password: pwNew,
        new_password_confirm: pwNewConfirm,
      })
      // Backend invalidates all sessions on success — proactively log
      // out and bounce the user to /login so they sign in fresh with
      // the new password.
      setPwStep('success')
      setPwMsg('Password changed successfully. Signing you out...')
      window.setTimeout(() => {
        void logout()
      }, 1500)
    } catch (err) {
      const e = err as { response?: { data?: { detail?: string } } }
      setPwError(e?.response?.data?.detail || 'Failed to change password.')
    } finally {
      setPwLoading(false)
    }
  }

  const formatLastActive = (dateStr: string) => {
    const date = new Date(dateStr)
    const now = new Date()
    const diffMs = now.getTime() - date.getTime()
    const diffMin = Math.floor(diffMs / 60000)
    if (diffMin < 1) return 'Just now'
    if (diffMin < 60) return `${diffMin}m ago`
    const diffHr = Math.floor(diffMin / 60)
    if (diffHr < 24) return `${diffHr}h ago`
    const diffDays = Math.floor(diffHr / 24)
    return `${diffDays}d ago`
  }

  const truncateDevice = (device: string, maxLen = 60) => {
    if (device.length <= maxLen) return device
    return device.slice(0, maxLen) + '...'
  }

  const sessionList = Array.isArray(sessions) ? sessions : []

  return (
    <div className="page-container max-w-2xl">
      <div className="page-header">
        <h1 className="page-title">Settings</h1>
        <p className="page-description">Manage your profile and preferences</p>
      </div>

      <div className="space-y-6">
        <Card>
          <CardHeader>
            <CardTitle>Profile</CardTitle>
          </CardHeader>
          <form onSubmit={handleProfileUpdate} className="space-y-4">
            <div className="grid grid-cols-2 gap-3">
              <Input
                id="first_name"
                label="First Name"
                value={profile.first_name}
                onChange={(e) => setProfile((p) => ({ ...p, first_name: e.target.value }))}
              />
              <Input
                id="last_name"
                label="Last Name"
                value={profile.last_name}
                onChange={(e) => setProfile((p) => ({ ...p, last_name: e.target.value }))}
              />
            </div>
            <div>
              <label className="mb-1 block text-sm font-medium text-gray-700">
                Email
              </label>
              <div className="relative">
                <input
                  id="email"
                  type="email"
                  value={profile.email}
                  readOnly
                  disabled
                  className="h-10 w-full cursor-not-allowed rounded-lg border border-gray-200 bg-gray-50 pl-3 pr-9 text-sm text-gray-700"
                />
                <Lock className="pointer-events-none absolute right-3 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-gray-400" />
              </div>
              <p className="mt-1 text-xs text-gray-500">
                Your email is your account identifier and can't be changed. Contact{' '}
                <a
                  href="mailto:support@zynxtech.in"
                  className="font-medium text-primary-600 hover:text-primary-700"
                >
                  support
                </a>{' '}
                if you need to migrate to a new address.
              </p>
            </div>
            {profileMsg && (
              <p className={`text-sm ${profileMsg.includes('success') ? 'text-success-600' : 'text-danger-600'}`}>
                {profileMsg}
              </p>
            )}
            <Button type="submit" loading={profileLoading}>Save Changes</Button>
          </form>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Change Password</CardTitle>
          </CardHeader>

          {pwError && (
            <div className="mb-4 rounded-lg bg-danger-50 px-4 py-3 text-sm text-danger-700">
              {pwError}
            </div>
          )}
          {pwMsg && pwStep !== 'idle' && (
            <div
              className={
                'mb-4 rounded-lg px-4 py-3 text-sm ' +
                (pwStep === 'success'
                  ? 'bg-success-50 text-success-700'
                  : 'bg-primary-50 text-primary-700')
              }
            >
              {pwMsg}
            </div>
          )}

          {pwStep === 'idle' && (
            <div className="space-y-4">
              <p className="text-sm text-gray-600">
                For your security, password changes are now confirmed by a 6-digit code sent
                to your email. Click below to send the code to{' '}
                <strong className="text-gray-900">{user?.email}</strong>.
              </p>
              <Button onClick={() => void requestPasswordOTP()} loading={pwLoading}>
                <Mail className="mr-1.5 h-4 w-4" />
                Send verification code
              </Button>
            </div>
          )}

          {pwStep === 'awaiting_otp' && (
            <form onSubmit={confirmPasswordOTP} className="space-y-4">
              <div>
                <label className="mb-2 block text-sm font-medium text-gray-700">
                  Verification code
                </label>
                <OTPInput
                  value={pwOtp}
                  onChange={setPwOtp}
                  autoFocus
                  disabled={pwLoading}
                  error={!!pwError}
                />
                <p className="mt-2 text-xs text-gray-500">
                  We sent a {pwTtlMinutes}-minute code to{' '}
                  <strong className="text-gray-700">{user?.email}</strong>.{' '}
                  <button
                    type="button"
                    onClick={() => void requestPasswordOTP()}
                    disabled={pwLoading}
                    className="font-medium text-primary-600 hover:text-primary-700 disabled:cursor-not-allowed disabled:text-gray-400"
                  >
                    Resend
                  </button>
                </p>
              </div>

              <div>
                <Input
                  id="new_password"
                  label="New password"
                  type="password"
                  value={pwNew}
                  onChange={(e) => setPwNew(e.target.value)}
                  required
                  minLength={10}
                  disabled={pwLoading}
                  autoComplete="new-password"
                />
                <PasswordStrengthIndicator password={pwNew} />
              </div>

              <Input
                id="new_password_confirm"
                label="Confirm new password"
                type="password"
                value={pwNewConfirm}
                onChange={(e) => setPwNewConfirm(e.target.value)}
                required
                minLength={10}
                disabled={pwLoading}
                autoComplete="new-password"
              />

              <div className="flex items-center justify-between gap-2">
                <button
                  type="button"
                  onClick={resetPwWizard}
                  disabled={pwLoading}
                  className="inline-flex items-center gap-1 text-sm text-gray-500 hover:text-gray-700"
                >
                  <ArrowLeft className="h-4 w-4" />
                  Cancel
                </button>
                <Button type="submit" loading={pwLoading}>
                  Update password
                </Button>
              </div>
            </form>
          )}

          {pwStep === 'success' && (
            <div className="rounded-lg bg-success-50 px-4 py-4 text-sm text-success-700">
              Your password has been updated. All other sessions have been signed out and you'll
              be redirected to the login page in a moment.
            </div>
          )}
        </Card>

        <Card>
          <CardHeader>
            <div className="flex items-center justify-between">
              <CardTitle>Active Sessions</CardTitle>
              {sessionList.length > 1 && (
                <Button
                  variant="outline"
                  size="sm"
                  loading={logoutOthersMutation.isPending}
                  onClick={() => logoutOthersMutation.mutate()}
                >
                  Logout Other Sessions
                </Button>
              )}
            </div>
          </CardHeader>
          {sessionList.length === 0 ? (
            <p className="text-sm text-gray-500">No active sessions found.</p>
          ) : (
            <div className="divide-y divide-gray-100">
              {sessionList.map((session: any) => (
                <div key={session.id} className="flex items-start gap-3 py-3 first:pt-0 last:pb-0">
                  <div className="mt-0.5 flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-gray-100">
                    <Monitor className="h-4 w-4 text-gray-500" />
                  </div>
                  <div className="min-w-0 flex-1">
                    <p className="truncate text-sm font-medium text-gray-900">
                      {truncateDevice(session.device_info || 'Unknown device')}
                    </p>
                    <div className="mt-0.5 flex items-center gap-3 text-xs text-gray-500">
                      {session.ip_address && (
                        <span className="flex items-center gap-1">
                          <Globe className="h-3 w-3" />
                          {session.ip_address}
                        </span>
                      )}
                      <span className="flex items-center gap-1">
                        <Clock className="h-3 w-3" />
                        {formatLastActive(session.last_active)}
                      </span>
                    </div>
                  </div>
                </div>
              ))}
            </div>
          )}
        </Card>
      </div>
    </div>
  )
}
