import { useState } from 'react'
import { useNavigate } from 'react-router'
import { Lock } from 'lucide-react'
import { Button } from '@/components/ui/Button.tsx'
import { Input } from '@/components/ui/Input.tsx'
import { PasswordStrengthIndicator } from '@/components/auth/PasswordStrengthIndicator.tsx'
import { useAuth } from '@/contexts/AuthContext.tsx'
import { authApi } from '@/lib/api/endpoints/auth.ts'

export function ForceChangePasswordPage() {
  const navigate = useNavigate()
  const { updateUser, user } = useAuth()
  const [form, setForm] = useState({
    old_password: '',
    new_password: '',
    confirm_password: '',
  })
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)

  const handleChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    setForm(prev => ({ ...prev, [e.target.name]: e.target.value }))
    setError('')
  }

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setError('')

    if (form.new_password !== form.confirm_password) {
      setError('Passwords do not match.')
      return
    }

    setLoading(true)
    try {
      await authApi.changePassword({
        old_password: form.old_password,
        new_password: form.new_password,
      })
      // Update user state to clear must_change_password
      if (user) {
        updateUser({ ...user, must_change_password: false })
      }
      navigate('/dashboard', { replace: true })
    } catch (err: any) {
      const detail = err?.response?.data
      if (typeof detail === 'object') {
        const msgs = Object.values(detail).flat()
        setError(msgs.join(' ') || 'Failed to change password.')
      } else {
        setError('Failed to change password.')
      }
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="flex min-h-screen items-center justify-center bg-gray-50 px-4">
      <div className="w-full max-w-md">
        <div className="mb-8 text-center">
          <div className="mx-auto mb-4 flex h-14 w-14 items-center justify-center rounded-xl bg-amber-100">
            <Lock className="h-7 w-7 text-amber-600" />
          </div>
          <h1 className="text-2xl font-bold text-gray-900">Change Your Password</h1>
          <p className="mt-2 text-sm text-gray-500">
            Your password has expired or was reset by an admin. Please set a new password to continue.
          </p>
        </div>

        <div className="rounded-xl border border-gray-200 bg-white p-6 shadow-sm">
          <form onSubmit={handleSubmit} className="space-y-4">
            <Input
              id="old_password"
              name="old_password"
              type="password"
              label="Current / Temporary Password"
              value={form.old_password}
              onChange={handleChange}
              required
              autoFocus
            />
            <div>
              <Input
                id="new_password"
                name="new_password"
                type="password"
                label="New Password"
                value={form.new_password}
                onChange={handleChange}
                required
              />
              <PasswordStrengthIndicator password={form.new_password} />
            </div>
            <Input
              id="confirm_password"
              name="confirm_password"
              type="password"
              label="Confirm New Password"
              value={form.confirm_password}
              onChange={handleChange}
              required
            />

            {error && (
              <div className="rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">
                {error}
              </div>
            )}

            <Button type="submit" loading={loading} className="w-full">
              Set New Password
            </Button>
          </form>
        </div>
      </div>
    </div>
  )
}
