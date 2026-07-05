import { useState } from 'react'
import { Search, Plus, X, Copy, Check } from 'lucide-react'
import { useNavigate } from 'react-router'
import { Card } from '@/components/ui/Card.tsx'
import { Badge } from '@/components/ui/Badge.tsx'
import { Button } from '@/components/ui/Button.tsx'
import { Input } from '@/components/ui/Input.tsx'
import { DataTable, type Column } from '@/components/data/DataTable.tsx'
import { Pagination } from '@/components/data/Pagination.tsx'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { queryKeys } from '@/lib/queryKeys.ts'
import { adminApi } from '@/lib/api/endpoints/admin.ts'
import { formatDate } from '@/lib/formatters.ts'
import type { AdminUser } from '@/types/admin.ts'

const columns: Column<AdminUser>[] = [
  {
    key: 'email',
    header: 'Email',
    sortable: true,
    render: (u) => <span className="font-medium text-gray-900">{u.email}</span>,
  },
  {
    key: 'name',
    header: 'Name',
    render: (u) => `${u.first_name} ${u.last_name}`,
  },
  {
    key: 'role',
    header: 'Role',
    render: (u) => (
      <Badge variant={u.role === 'admin' ? 'danger' : 'default'}>
        {u.role}
      </Badge>
    ),
  },
  {
    key: 'accounts',
    header: 'Accounts',
    render: (u) => String(u.accounts_count),
  },
  {
    key: 'transactions',
    header: 'Transactions',
    render: (u) => String(u.transactions_count),
  },
  {
    key: 'joined',
    header: 'Joined',
    sortable: true,
    render: (u) => formatDate(u.date_joined),
  },
]

export function AdminUsersPage() {
  const navigate = useNavigate()
  const queryClient = useQueryClient()
  const [page, setPage] = useState(1)
  const [search, setSearch] = useState('')
  const [showCreateModal, setShowCreateModal] = useState(false)

  const { data, isLoading } = useQuery({
    queryKey: queryKeys.admin.users.list({ page, search: search || undefined }),
    queryFn: () => adminApi.listUsers({ page, search: search || undefined, page_size: 20 }),
  })

  const totalPages = data ? Math.ceil(data.count / 20) : 0

  return (
    <div className="page-container">
      <div className="page-header flex items-start justify-between">
        <div>
          <h1 className="page-title">User Management</h1>
          <p className="page-description">{data?.count ?? 0} users</p>
        </div>
        <Button onClick={() => setShowCreateModal(true)} size="sm">
          <Plus className="h-4 w-4" />
          Create User
        </Button>
      </div>

      <Card padding="sm" className="mb-6">
        <div className="relative">
          <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-gray-400" />
          <input
            type="text"
            placeholder="Search users by email or name..."
            value={search}
            onChange={(e) => { setSearch(e.target.value); setPage(1) }}
            className="w-full rounded-lg border border-gray-300 py-2 pl-9 pr-3 text-sm focus:border-primary-500 focus:outline-none focus:ring-1 focus:ring-primary-500"
          />
        </div>
      </Card>

      <Card padding="none">
        <DataTable
          columns={columns}
          data={data?.results ?? []}
          keyExtractor={(u) => u.id}
          loading={isLoading}
          emptyTitle="No users found"
          onRowClick={(u) => navigate(`/admin/users/${u.id}`)}
        />
        {data && data.count > 0 && (
          <Pagination
            currentPage={page}
            totalPages={totalPages}
            totalCount={data.count}
            pageSize={20}
            onPageChange={setPage}
          />
        )}
      </Card>

      {showCreateModal && (
        <CreateUserModal
          onClose={() => setShowCreateModal(false)}
          onCreated={() => {
            queryClient.invalidateQueries({ queryKey: queryKeys.admin.users.all })
          }}
        />
      )}
    </div>
  )
}

function CreateUserModal({ onClose, onCreated }: { onClose: () => void; onCreated: () => void }) {
  const [form, setForm] = useState({
    email: '',
    first_name: '',
    last_name: '',
    user_group: '',
  })
  const [error, setError] = useState('')
  const [tempPassword, setTempPassword] = useState<string | null>(null)
  const [copied, setCopied] = useState(false)

  const { data: groups } = useQuery({
    queryKey: ['admin', 'groups'],
    queryFn: () => adminApi.listGroups(),
  })

  const createMutation = useMutation({
    mutationFn: (data: { email: string; first_name?: string; last_name?: string; user_group?: string }) =>
      adminApi.createUser(data),
    onSuccess: (result: any) => {
      setTempPassword(result.temporary_password)
      onCreated()
    },
    onError: (err: any) => {
      const detail = err?.response?.data
      if (typeof detail === 'object') {
        const msgs = Object.values(detail).flat()
        setError(msgs.join(' ') || 'Failed to create user.')
      } else {
        setError('Failed to create user.')
      }
    },
  })

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault()
    setError('')
    const payload: { email: string; first_name?: string; last_name?: string; user_group?: string } = {
      email: form.email,
    }
    if (form.first_name) payload.first_name = form.first_name
    if (form.last_name) payload.last_name = form.last_name
    if (form.user_group) payload.user_group = form.user_group
    createMutation.mutate(payload)
  }

  const handleCopy = async () => {
    if (tempPassword) {
      await navigator.clipboard.writeText(tempPassword)
      setCopied(true)
      setTimeout(() => setCopied(false), 2000)
    }
  }

  const groupList = Array.isArray(groups) ? groups : []

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50" onClick={onClose}>
      <div
        className="w-full max-w-md rounded-xl bg-white p-6 shadow-xl"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="mb-4 flex items-center justify-between">
          <h2 className="text-lg font-semibold text-gray-900">
            {tempPassword ? 'User Created' : 'Create User'}
          </h2>
          <button onClick={onClose} className="rounded-lg p-1 text-gray-400 hover:bg-gray-100 hover:text-gray-600">
            <X className="h-5 w-5" />
          </button>
        </div>

        {tempPassword ? (
          <div className="space-y-4">
            <p className="text-sm text-gray-600">
              The user has been created. Share the temporary password below. They will be required to change it on first login.
            </p>
            <div className="rounded-lg border border-amber-200 bg-amber-50 p-4">
              <p className="mb-1 text-xs font-medium text-amber-700">Temporary Password</p>
              <div className="flex items-center gap-2">
                <code className="flex-1 break-all text-sm font-mono font-semibold text-amber-900">
                  {tempPassword}
                </code>
                <button
                  onClick={handleCopy}
                  className="shrink-0 rounded-md p-1.5 text-amber-600 hover:bg-amber-100"
                  title="Copy password"
                >
                  {copied ? <Check className="h-4 w-4" /> : <Copy className="h-4 w-4" />}
                </button>
              </div>
            </div>
            <Button onClick={onClose} className="w-full">Done</Button>
          </div>
        ) : (
          <form onSubmit={handleSubmit} className="space-y-4">
            <Input
              id="create_email"
              label="Email"
              type="email"
              value={form.email}
              onChange={(e) => setForm(f => ({ ...f, email: e.target.value }))}
              required
              autoFocus
            />
            <div className="grid grid-cols-2 gap-3">
              <Input
                id="create_first_name"
                label="First Name"
                value={form.first_name}
                onChange={(e) => setForm(f => ({ ...f, first_name: e.target.value }))}
              />
              <Input
                id="create_last_name"
                label="Last Name"
                value={form.last_name}
                onChange={(e) => setForm(f => ({ ...f, last_name: e.target.value }))}
              />
            </div>
            <div>
              <label htmlFor="create_user_group" className="mb-1 block text-sm font-medium text-gray-700">
                User Group
              </label>
              <select
                id="create_user_group"
                value={form.user_group}
                onChange={(e) => setForm(f => ({ ...f, user_group: e.target.value }))}
                className="w-full rounded-lg border border-gray-300 px-3 py-2 text-sm focus:border-primary-500 focus:outline-none focus:ring-1 focus:ring-primary-500"
              >
                <option value="">None</option>
                {groupList.map((g: any) => (
                  <option key={g.id} value={g.id}>{g.name}</option>
                ))}
              </select>
            </div>

            {error && (
              <div className="rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">
                {error}
              </div>
            )}

            <div className="flex gap-3">
              <Button type="button" variant="outline" onClick={onClose} className="flex-1">
                Cancel
              </Button>
              <Button type="submit" loading={createMutation.isPending} className="flex-1">
                Create User
              </Button>
            </div>
          </form>
        )}
      </div>
    </div>
  )
}
