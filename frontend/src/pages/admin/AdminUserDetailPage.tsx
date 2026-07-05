import { useState } from 'react'
import { useParams, useNavigate } from 'react-router'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { ArrowLeft, Shield, Key, Power, Monitor, Wallet, Receipt, RefreshCw, TrendingUp, CreditCard } from 'lucide-react'
import { Button } from '@/components/ui/Button.tsx'
import { Badge } from '@/components/ui/Badge.tsx'
import { Card, CardHeader, CardTitle } from '@/components/ui/Card.tsx'
import { KPICard } from '@/components/data/KPICard.tsx'
import { Select } from '@/components/ui/Select.tsx'
import { Modal } from '@/components/ui/Modal.tsx'
import { Skeleton } from '@/components/ui/Skeleton.tsx'
import { queryKeys } from '@/lib/queryKeys.ts'
import { adminApi } from '@/lib/api/endpoints/admin.ts'
import { formatDateTime, formatDate } from '@/lib/formatters.ts'
import type { UserGroup, UserSession } from '@/types/admin.ts'

interface UserOverview {
  accounts_count: number
  transactions_count: number
  recurring_rules_count: number
  investments_count: number
  liabilities_count: number
}

export function AdminUserDetailPage() {
  const { id } = useParams<{ id: string }>()
  const navigate = useNavigate()
  const queryClient = useQueryClient()

  const [resetPwOpen, setResetPwOpen] = useState(false)
  const [tempPassword, setTempPassword] = useState('')
  const [selectedGroup, setSelectedGroup] = useState<string>('')
  const [groupDirty, setGroupDirty] = useState(false)

  // Fetch user data
  const { data: user, isLoading } = useQuery({
    queryKey: queryKeys.admin.users.detail(id!),
    queryFn: () => adminApi.getUser(id!),
    enabled: !!id,
  })

  // Fetch user overview
  const { data: overview } = useQuery<UserOverview>({
    queryKey: [...queryKeys.admin.users.all, 'overview', id],
    queryFn: () => adminApi.getUserOverview(id!),
    enabled: !!id,
  })

  // Fetch user sessions
  const { data: sessions } = useQuery<UserSession[]>({
    queryKey: [...queryKeys.admin.users.all, 'sessions', id],
    queryFn: () => adminApi.getUserSessions(id!),
    enabled: !!id,
  })

  // Fetch groups for dropdown
  const { data: groups } = useQuery<UserGroup[]>({
    queryKey: ['admin', 'groups'],
    queryFn: () => adminApi.listGroups(),
  })

  // Initialize selected group when user data loads
  const currentGroupId = user?.user_group?.id ?? ''
  if (user && !groupDirty && selectedGroup !== currentGroupId) {
    setSelectedGroup(currentGroupId)
  }

  // Mutations
  const updateMutation = useMutation({
    mutationFn: (data: { is_active?: boolean; user_group?: string | null }) =>
      adminApi.updateUser(id!, data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: queryKeys.admin.users.all })
      setGroupDirty(false)
    },
  })

  const resetPwMutation = useMutation({
    mutationFn: () => adminApi.resetPassword(id!),
    onSuccess: (data: { temporary_password: string }) => {
      setTempPassword(data.temporary_password)
      queryClient.invalidateQueries({ queryKey: queryKeys.admin.users.all })
    },
  })

  const fullName = user ? `${user.first_name} ${user.last_name}`.trim() || user.email : ''

  const groupOptions = (groups ?? []).map((g) => ({ value: g.id, label: g.name }))

  if (isLoading) {
    return (
      <div className="page-container">
        <Skeleton className="mb-4 h-8 w-48" />
        <Skeleton className="mb-6 h-24 w-full" />
        <div className="grid grid-cols-5 gap-4">
          {Array.from({ length: 5 }).map((_, i) => (
            <Skeleton key={i} className="h-24" />
          ))}
        </div>
      </div>
    )
  }

  if (!user) {
    return (
      <div className="page-container">
        <p className="text-gray-500">User not found.</p>
      </div>
    )
  }

  return (
    <div className="page-container">
      {/* Header */}
      <div className="mb-6">
        <button
          onClick={() => navigate('/admin/users')}
          className="mb-4 inline-flex items-center gap-1.5 text-sm text-gray-500 hover:text-gray-700"
        >
          <ArrowLeft className="h-4 w-4" />
          Back to Users
        </button>

        <div className="flex items-start justify-between">
          <div>
            <h1 className="page-title">{fullName}</h1>
            <p className="mt-1 text-sm text-gray-500">{user.email}</p>
            <div className="mt-3 flex flex-wrap items-center gap-2">
              {user.user_group ? (
                <Badge variant="info">{user.user_group.name}</Badge>
              ) : (
                <Badge variant="default">{user.role}</Badge>
              )}
              <Badge variant={user.is_active ? 'success' : 'danger'}>
                {user.is_active ? 'Active' : 'Inactive'}
              </Badge>
              {user.must_change_password && (
                <Badge variant="warning">Must change password</Badge>
              )}
            </div>
          </div>
          <p className="text-sm text-gray-500">
            Member since {formatDate(user.date_joined)}
          </p>
        </div>
      </div>

      {/* KPI Cards */}
      {overview && (
        <div className="mb-6 grid grid-cols-2 gap-4 sm:grid-cols-3 lg:grid-cols-5">
          <KPICard
            title="Accounts"
            value={String(overview.accounts_count)}
            icon={Wallet}
            iconColor="text-primary-600"
            iconBg="bg-primary-50"
          />
          <KPICard
            title="Transactions"
            value={String(overview.transactions_count)}
            icon={Receipt}
            iconColor="text-success-600"
            iconBg="bg-success-50"
          />
          <KPICard
            title="Recurring Rules"
            value={String(overview.recurring_rules_count)}
            icon={RefreshCw}
            iconColor="text-warning-600"
            iconBg="bg-warning-50"
          />
          <KPICard
            title="Investments"
            value={String(overview.investments_count)}
            icon={TrendingUp}
            iconColor="text-info-600"
            iconBg="bg-blue-50"
          />
          <KPICard
            title="Liabilities"
            value={String(overview.liabilities_count)}
            icon={CreditCard}
            iconColor="text-danger-600"
            iconBg="bg-danger-50"
          />
        </div>
      )}

      <div className="grid gap-6 lg:grid-cols-2">
        {/* Actions Card */}
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Shield className="h-5 w-5 text-gray-400" />
              Actions
            </CardTitle>
          </CardHeader>
          <div className="space-y-4">
            {/* Group Select */}
            <div className="flex items-end gap-3">
              <div className="flex-1">
                <Select
                  id="user-group"
                  label="User Group"
                  options={groupOptions}
                  placeholder="No group"
                  value={selectedGroup}
                  onChange={(e) => {
                    setSelectedGroup(e.target.value)
                    setGroupDirty(true)
                  }}
                />
              </div>
              <Button
                size="sm"
                disabled={!groupDirty || updateMutation.isPending}
                loading={updateMutation.isPending}
                onClick={() =>
                  updateMutation.mutate({
                    user_group: selectedGroup || null,
                  })
                }
              >
                Save
              </Button>
            </div>

            {/* Toggle Active */}
            <div className="flex items-center justify-between rounded-lg border border-gray-200 p-3">
              <div className="flex items-center gap-2">
                <Power className="h-4 w-4 text-gray-400" />
                <span className="text-sm text-gray-700">
                  Account is {user.is_active ? 'active' : 'inactive'}
                </span>
              </div>
              <Button
                size="sm"
                variant={user.is_active ? 'danger' : 'primary'}
                loading={updateMutation.isPending}
                onClick={() =>
                  updateMutation.mutate({ is_active: !user.is_active })
                }
              >
                {user.is_active ? 'Deactivate' : 'Activate'}
              </Button>
            </div>

            {/* Reset Password */}
            <div className="flex items-center justify-between rounded-lg border border-gray-200 p-3">
              <div className="flex items-center gap-2">
                <Key className="h-4 w-4 text-gray-400" />
                <span className="text-sm text-gray-700">Reset password</span>
              </div>
              <Button
                size="sm"
                variant="outline"
                onClick={() => {
                  setTempPassword('')
                  setResetPwOpen(true)
                }}
              >
                Reset
              </Button>
            </div>
          </div>
        </Card>

        {/* Active Sessions Card */}
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Monitor className="h-5 w-5 text-gray-400" />
              Active Sessions
            </CardTitle>
          </CardHeader>
          {sessions && sessions.length > 0 ? (
            <div className="overflow-x-auto">
              <table className="w-full text-sm">
                <thead>
                  <tr className="border-b border-gray-200 text-left text-xs font-medium uppercase text-gray-500">
                    <th className="pb-2 pr-4">Device</th>
                    <th className="pb-2 pr-4">IP</th>
                    <th className="pb-2">Last Active</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-gray-100">
                  {sessions.map((s) => (
                    <tr key={s.id}>
                      <td className="py-2 pr-4 text-gray-700">{s.device_info || 'Unknown'}</td>
                      <td className="py-2 pr-4 text-gray-500">{s.ip_address ?? '—'}</td>
                      <td className="py-2 text-gray-500">{formatDateTime(s.last_active)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          ) : (
            <p className="text-sm text-gray-500">No active sessions</p>
          )}
        </Card>
      </div>

      {/* Reset Password Modal */}
      <Modal
        open={resetPwOpen}
        onOpenChange={setResetPwOpen}
        title="Reset Password"
        description={
          tempPassword
            ? 'Password has been reset successfully.'
            : `Reset password for ${user.email}? They will be required to change it on next login.`
        }
      >
        {tempPassword ? (
          <div className="space-y-4">
            <div className="rounded-lg border border-warning-200 bg-warning-50 p-4">
              <p className="mb-1 text-xs font-medium text-warning-700">
                Temporary Password
              </p>
              <p className="font-mono text-sm font-semibold text-warning-900 select-all">
                {tempPassword}
              </p>
              <p className="mt-2 text-xs text-warning-600">
                Copy this password and share it securely with the user.
              </p>
            </div>
            <Button variant="outline" className="w-full" onClick={() => setResetPwOpen(false)}>
              Close
            </Button>
          </div>
        ) : (
          <div className="flex gap-3">
            <Button
              variant="outline"
              className="flex-1"
              onClick={() => setResetPwOpen(false)}
            >
              Cancel
            </Button>
            <Button
              variant="danger"
              className="flex-1"
              loading={resetPwMutation.isPending}
              onClick={() => resetPwMutation.mutate()}
            >
              Reset
            </Button>
          </div>
        )}
      </Modal>
    </div>
  )
}
