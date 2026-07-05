import { useEffect, useMemo, useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { Lock, Monitor, Users, Plus, Pencil, Shield, Sparkles } from 'lucide-react'

import { Card, CardHeader, CardTitle } from '@/components/ui/Card.tsx'
import { Button } from '@/components/ui/Button.tsx'
import { Badge } from '@/components/ui/Badge.tsx'
import { Modal } from '@/components/ui/Modal.tsx'
import { Input } from '@/components/ui/Input.tsx'
import { FeatureCheckboxGrid } from '@/components/admin/FeatureCheckboxGrid.tsx'
import { adminApi } from '@/lib/api/endpoints/admin.ts'
import type { FeaturePermission, UserGroup } from '@/types/admin.ts'

type ModalMode =
  | { kind: 'closed' }
  | { kind: 'create' }
  | { kind: 'edit'; group: UserGroup }

interface GroupFormState {
  name: string
  description: string
  priority: number
  featureIds: string[]
}

const EMPTY_FORM: GroupFormState = {
  name: '',
  description: '',
  priority: 10,
  featureIds: [],
}

/**
 * Slug preview shown to admins below the name field. Mirrors what
 * Django's slugify would produce: lowercase, hyphenated, ASCII letters
 * and digits only. The backend re-derives this on create, so this is
 * cosmetic — it just lets admins see the URL-friendly identifier.
 */
function previewSlug(name: string): string {
  return (name || '')
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, '-')
    .replace(/^-+|-+$/g, '')
}

export function AdminSettingsPage() {
  const queryClient = useQueryClient()
  const [mode, setMode] = useState<ModalMode>({ kind: 'closed' })
  const [form, setForm] = useState<GroupFormState>(EMPTY_FORM)
  const [error, setError] = useState('')

  // Fetch groups + features
  const { data: groups, isLoading: groupsLoading } = useQuery<UserGroup[]>({
    queryKey: ['admin', 'groups'],
    queryFn: () => adminApi.listGroups(),
  })

  const { data: features } = useQuery<FeaturePermission[]>({
    queryKey: ['admin', 'features'],
    queryFn: () => adminApi.listFeatures(),
  })

  // Sync form when the modal opens
  useEffect(() => {
    if (mode.kind === 'create') {
      setForm(EMPTY_FORM)
      setError('')
    } else if (mode.kind === 'edit') {
      setForm({
        name: mode.group.name,
        description: mode.group.description || '',
        priority: mode.group.priority,
        featureIds: mode.group.features.map((f) => f.id),
      })
      setError('')
    }
  }, [mode])

  // Mutations
  const createMutation = useMutation({
    mutationFn: (data: { name: string; description?: string; priority: number; feature_ids: string[] }) =>
      adminApi.createGroup(data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['admin', 'groups'] })
      setMode({ kind: 'closed' })
    },
    onError: (err: { response?: { data?: { name?: string[]; detail?: string } } }) => {
      const data = err?.response?.data
      if (data?.name?.[0]) setError(data.name[0])
      else if (data?.detail) setError(data.detail)
      else setError('Could not create the group. Please try again.')
    },
  })

  const updateMutation = useMutation({
    mutationFn: (params: {
      groupId: string
      data: { name?: string; description?: string; priority?: number; feature_ids?: string[] }
    }) => adminApi.updateGroup(params.groupId, params.data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['admin', 'groups'] })
      setMode({ kind: 'closed' })
    },
    onError: (err: { response?: { data?: { detail?: string } } }) => {
      setError(err?.response?.data?.detail || 'Could not save changes. Please try again.')
    },
  })

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault()
    setError('')
    const trimmedName = form.name.trim()
    if (!trimmedName) {
      setError('Name is required.')
      return
    }
    if (form.featureIds.length === 0) {
      setError('Please assign at least one feature to the group.')
      return
    }
    if (mode.kind === 'create') {
      createMutation.mutate({
        name: trimmedName,
        description: form.description.trim() || undefined,
        priority: form.priority,
        feature_ids: form.featureIds,
      })
    } else if (mode.kind === 'edit') {
      updateMutation.mutate({
        groupId: mode.group.id,
        data: {
          name: trimmedName,
          description: form.description.trim(),
          priority: form.priority,
          feature_ids: form.featureIds,
        },
      })
    }
  }

  const isSubmitting = createMutation.isPending || updateMutation.isPending
  const isEdit = mode.kind === 'edit'
  const slugPreview = useMemo(() => previewSlug(form.name), [form.name])

  return (
    <div className="page-container max-w-5xl">
      <div className="page-header">
        <h1 className="page-title">System Settings</h1>
        <p className="page-description">Manage groups, permissions, and policies</p>
      </div>

      <div className="space-y-6">
        {/* User Groups */}
        <Card>
          {/* CardHeader is a flex row, so we use a plain stacked block
              here instead — the title+button live on row 1 and the
              helper text wraps cleanly on row 2 below. */}
          <div className="mb-4">
            <div className="flex items-center justify-between">
              <CardTitle className="flex items-center gap-2">
                <Users className="h-5 w-5 text-gray-400" />
                User Groups
              </CardTitle>
              <Button size="sm" onClick={() => setMode({ kind: 'create' })}>
                <Plus className="mr-1.5 h-4 w-4" />
                Create Group
              </Button>
            </div>
            <p className="mt-1 text-sm text-gray-500">
              Define roles and pick which features each group can access. Users inherit
              all the features of the group they belong to.
            </p>
          </div>

          <div className="space-y-2">
            {groupsLoading && (
              <div className="flex h-24 items-center justify-center">
                <div className="h-6 w-6 animate-spin rounded-full border-4 border-primary-500 border-t-transparent" />
              </div>
            )}
            {(groups ?? []).map((group) => (
              <div
                key={group.id}
                className="flex items-center justify-between gap-3 rounded-lg border border-gray-200 p-3 hover:border-primary-200 hover:bg-gray-50/50"
              >
                <div className="flex min-w-0 items-center gap-3">
                  <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg bg-primary-50 text-primary-600">
                    <Shield className="h-5 w-5" />
                  </div>
                  <div className="min-w-0">
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="text-sm font-semibold text-gray-900">{group.name}</span>
                      <span className="font-mono text-[11px] text-gray-400">{group.slug}</span>
                      {group.is_default && (
                        <Badge variant="success">Default</Badge>
                      )}
                    </div>
                    {group.description && (
                      <p className="mt-0.5 text-xs text-gray-500">{group.description}</p>
                    )}
                  </div>
                </div>
                <div className="flex items-center gap-2 shrink-0">
                  <Badge variant="default">{group.users_count} users</Badge>
                  <Badge variant="info">{group.features.length} features</Badge>
                  <Button
                    size="sm"
                    variant="outline"
                    onClick={() => setMode({ kind: 'edit', group })}
                  >
                    <Pencil className="mr-1 h-3.5 w-3.5" />
                    Edit
                  </Button>
                </div>
              </div>
            ))}
            {groups && groups.length === 0 && !groupsLoading && (
              <p className="py-4 text-center text-sm text-gray-500">No groups created yet.</p>
            )}
          </div>
        </Card>

        {/* Password Policy */}
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Lock className="h-5 w-5 text-gray-400" />
              Password Policy
            </CardTitle>
          </CardHeader>
          <div className="space-y-3">
            <div className="flex items-center justify-between rounded-lg border border-gray-200 p-3">
              <span className="text-sm text-gray-700">Minimum length</span>
              <span className="text-sm font-medium text-gray-900">10 characters</span>
            </div>
            <div className="flex items-center justify-between rounded-lg border border-gray-200 p-3">
              <span className="text-sm text-gray-700">Requirements</span>
              <span className="text-sm font-medium text-gray-900">
                Uppercase, lowercase, digit, special character
              </span>
            </div>
            <div className="flex items-center justify-between rounded-lg border border-gray-200 p-3">
              <span className="text-sm text-gray-700">Expiry</span>
              <span className="text-sm font-medium text-gray-900">180 days</span>
            </div>
          </div>
        </Card>

        {/* Session Policy */}
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Monitor className="h-5 w-5 text-gray-400" />
              Session Policy
            </CardTitle>
          </CardHeader>
          <div className="space-y-3">
            <div className="flex items-center justify-between rounded-lg border border-gray-200 p-3">
              <span className="text-sm text-gray-700">Max concurrent sessions</span>
              <span className="text-sm font-medium text-gray-900">2</span>
            </div>
            <div className="flex items-center justify-between rounded-lg border border-gray-200 p-3">
              <span className="text-sm text-gray-700">Limit exceeded behavior</span>
              <span className="text-sm font-medium text-gray-900">
                Oldest session auto-terminated
              </span>
            </div>
          </div>
        </Card>
      </div>

      {/* Create / Edit Group modal */}
      <Modal
        open={mode.kind !== 'closed'}
        onOpenChange={(open) => {
          if (!open) setMode({ kind: 'closed' })
        }}
        title={isEdit ? 'Edit user group' : 'Create user group'}
        description={
          isEdit
            ? 'Update the name, description, and features assigned to this group.'
            : 'Define a new user group and pick which features its members can use.'
        }
        className="w-full max-w-3xl"
      >
        <form onSubmit={handleSubmit} className="space-y-5">
          {error && (
            <div className="rounded-lg bg-danger-50 px-4 py-3 text-sm text-danger-700">
              {error}
            </div>
          )}

          <div className="grid gap-4 sm:grid-cols-2">
            <div>
              <Input
                id="group-name"
                label="Group name"
                value={form.name}
                onChange={(e) => setForm((f) => ({ ...f, name: e.target.value }))}
                placeholder="e.g. Premium Users"
                required
                autoFocus={!isEdit}
                disabled={isSubmitting}
              />
              <p className="mt-1 text-xs text-gray-500">
                URL slug:{' '}
                <span className="font-mono text-gray-700">
                  {slugPreview || (isEdit ? mode.group.slug : 'auto-generated')}
                </span>
              </p>
            </div>
            <Input
              id="group-priority"
              label="Priority"
              type="number"
              value={String(form.priority)}
              onChange={(e) =>
                setForm((f) => ({ ...f, priority: parseInt(e.target.value, 10) || 0 }))
              }
              disabled={isSubmitting}
            />
          </div>

          <Input
            id="group-description"
            label="Description"
            value={form.description}
            onChange={(e) => setForm((f) => ({ ...f, description: e.target.value }))}
            placeholder="What is this group for? Who should be in it?"
            disabled={isSubmitting}
          />

          <div>
            <div className="mb-3 flex items-center justify-between">
              <div>
                <h3 className="text-sm font-semibold text-gray-900">Feature access</h3>
                <p className="text-xs text-gray-500">
                  Tick the features members of this group should be able to use.
                </p>
              </div>
              <span className="rounded-full bg-primary-50 px-2.5 py-0.5 text-xs font-medium text-primary-700">
                <Sparkles className="mr-1 inline h-3 w-3" />
                {form.featureIds.length} selected
              </span>
            </div>

            {features ? (
              <FeatureCheckboxGrid
                features={features}
                selectedIds={form.featureIds}
                onChange={(ids) => setForm((f) => ({ ...f, featureIds: ids }))}
                disabled={isSubmitting}
              />
            ) : (
              <div className="flex h-32 items-center justify-center rounded-lg border border-gray-200">
                <div className="h-6 w-6 animate-spin rounded-full border-4 border-primary-500 border-t-transparent" />
              </div>
            )}
          </div>

          <div className="flex justify-end gap-2 border-t border-gray-200 pt-4">
            <Button
              type="button"
              variant="outline"
              onClick={() => setMode({ kind: 'closed' })}
              disabled={isSubmitting}
            >
              Cancel
            </Button>
            <Button type="submit" loading={isSubmitting} disabled={isSubmitting}>
              {isEdit ? 'Save changes' : 'Create group'}
            </Button>
          </div>
        </form>
      </Modal>
    </div>
  )
}
