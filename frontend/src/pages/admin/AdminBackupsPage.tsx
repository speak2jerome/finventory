import { useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import {
  AlertTriangle,
  Calendar,
  CheckCircle2,
  Clock,
  Database,
  Download,
  HardDrive,
  Loader2,
  Play,
  RotateCcw,
  Save,
  Trash2,
  XCircle,
} from 'lucide-react'

import { Button } from '@/components/ui/Button.tsx'
import { Badge } from '@/components/ui/Badge.tsx'
import { Card, CardTitle } from '@/components/ui/Card.tsx'
import { Modal } from '@/components/ui/Modal.tsx'
import { adminApi } from '@/lib/api/endpoints/admin.ts'

interface BackupSchedule {
  id: number
  enabled: boolean
  hour: number
  minute: number
  retention_days: number
  backup_directory: string
  last_run_at: string | null
  last_run_status: string
  last_run_error: string
}

interface BackupRecord {
  id: string
  triggered_by: 'manual' | 'scheduled'
  triggered_by_user_email: string | null
  file_name: string
  file_size_bytes: number
  file_exists: boolean
  db_engine: string
  db_name: string
  status: 'pending' | 'success' | 'failed'
  error: string
  notes: string
  duration_ms: number
  restored_at: string | null
  restored_by_user_email: string | null
  created_at: string
}

function formatBytes(bytes: number): string {
  if (!bytes) return '—'
  const units = ['B', 'KB', 'MB', 'GB']
  let i = 0
  let n = bytes
  while (n >= 1024 && i < units.length - 1) {
    n /= 1024
    i += 1
  }
  return `${n.toFixed(n < 10 && i > 0 ? 1 : 0)} ${units[i]}`
}

function formatDateTime(iso: string | null): string {
  if (!iso) return '—'
  const d = new Date(iso)
  return d.toLocaleString('en-IN', {
    dateStyle: 'medium', timeStyle: 'short', hour12: false,
  })
}

function formatTime12(hour: number, minute: number): string {
  const d = new Date()
  d.setHours(hour, minute, 0, 0)
  return d.toLocaleTimeString('en-IN', { hour: 'numeric', minute: '2-digit', hour12: true })
}

export function AdminBackupsPage() {
  const queryClient = useQueryClient()

  const { data: schedule, isLoading: scheduleLoading } = useQuery<BackupSchedule>({
    queryKey: ['admin', 'dbops', 'schedule'],
    queryFn: () => adminApi.getBackupSchedule(),
  })

  const { data: backups, isLoading: backupsLoading } = useQuery<BackupRecord[]>({
    queryKey: ['admin', 'dbops', 'backups'],
    queryFn: () => adminApi.listBackups(),
  })

  // Local form state mirrors the schedule for editing.
  const [form, setForm] = useState<Partial<BackupSchedule>>({})
  const [scheduleMsg, setScheduleMsg] = useState<{ kind: 'success' | 'error'; text: string } | null>(null)

  const merged = { ...(schedule ?? {}), ...form } as BackupSchedule

  const updateMutation = useMutation({
    mutationFn: (data: Partial<BackupSchedule>) => adminApi.updateBackupSchedule(data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['admin', 'dbops', 'schedule'] })
      setForm({})
      setScheduleMsg({ kind: 'success', text: 'Schedule updated. The next backup will run at the new time.' })
    },
    onError: (err: { response?: { data?: { detail?: string } } }) => {
      setScheduleMsg({
        kind: 'error',
        text: err?.response?.data?.detail || 'Could not save the schedule. Please try again.',
      })
    },
  })

  const createMutation = useMutation({
    mutationFn: () => adminApi.createBackup({}),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['admin', 'dbops', 'backups'] })
      queryClient.invalidateQueries({ queryKey: ['admin', 'dbops', 'schedule'] })
    },
  })

  const [restoreTarget, setRestoreTarget] = useState<BackupRecord | null>(null)
  const restoreMutation = useMutation({
    mutationFn: (id: string) => adminApi.restoreBackup(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['admin', 'dbops', 'backups'] })
      setRestoreTarget(null)
    },
  })

  const [deleteTarget, setDeleteTarget] = useState<BackupRecord | null>(null)
  const deleteMutation = useMutation({
    mutationFn: (id: string) => adminApi.deleteBackup(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['admin', 'dbops', 'backups'] })
      setDeleteTarget(null)
    },
  })

  const lastSuccess = (backups ?? []).find((b) => b.status === 'success')

  return (
    <div className="page-container max-w-6xl">
      <div className="page-header">
        <h1 className="page-title">Database Backups</h1>
        <p className="page-description">
          Configure the daily backup schedule, trigger manual backups, restore from a snapshot, or
          download a copy.
        </p>
      </div>

      <div className="space-y-6">
        {/* KPI strip */}
        <div className="grid gap-4 sm:grid-cols-3">
          <Card className="flex items-center gap-3">
            <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-primary-50 text-primary-600">
              <Database className="h-5 w-5" />
            </div>
            <div>
              <div className="text-xs uppercase tracking-wider text-gray-500">Total backups</div>
              <div className="text-xl font-semibold text-gray-900">{backups?.length ?? 0}</div>
            </div>
          </Card>
          <Card className="flex items-center gap-3">
            <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-success-50 text-success-600">
              <CheckCircle2 className="h-5 w-5" />
            </div>
            <div>
              <div className="text-xs uppercase tracking-wider text-gray-500">Last successful</div>
              <div className="text-sm font-semibold text-gray-900">
                {lastSuccess ? formatDateTime(lastSuccess.created_at) : '—'}
              </div>
              {lastSuccess && (
                <div className="text-xs text-gray-500">
                  {formatBytes(lastSuccess.file_size_bytes)} · {lastSuccess.triggered_by}
                </div>
              )}
            </div>
          </Card>
          <Card className="flex items-center gap-3">
            <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-amber-50 text-amber-600">
              <Clock className="h-5 w-5" />
            </div>
            <div>
              <div className="text-xs uppercase tracking-wider text-gray-500">Next scheduled</div>
              <div className="text-sm font-semibold text-gray-900">
                {schedule
                  ? schedule.enabled
                    ? `Daily at ${formatTime12(schedule.hour, schedule.minute)} IST`
                    : 'Disabled'
                  : '—'}
              </div>
            </div>
          </Card>
        </div>

        {/* Schedule editor */}
        <Card>
          <div className="mb-4 flex items-center justify-between gap-3">
            <CardTitle className="flex items-center gap-2">
              <Calendar className="h-5 w-5 text-gray-400" />
              Daily backup schedule
            </CardTitle>
            <Button
              size="sm"
              variant="outline"
              onClick={() => createMutation.mutate()}
              loading={createMutation.isPending}
            >
              <Play className="mr-1.5 h-4 w-4" />
              Run backup now
            </Button>
          </div>

          {scheduleLoading && (
            <div className="flex h-24 items-center justify-center">
              <Loader2 className="h-6 w-6 animate-spin text-primary-500" />
            </div>
          )}

          {schedule && (
            <div className="space-y-4">
              {scheduleMsg && (
                <div
                  className={
                    'rounded-lg px-4 py-3 text-sm ' +
                    (scheduleMsg.kind === 'success'
                      ? 'bg-success-50 text-success-700'
                      : 'bg-danger-50 text-danger-700')
                  }
                >
                  {scheduleMsg.text}
                </div>
              )}
              {createMutation.isError && (
                <div className="rounded-lg bg-danger-50 px-4 py-3 text-sm text-danger-700">
                  Backup failed:{' '}
                  {(createMutation.error as { response?: { data?: { detail?: string } } })?.response
                    ?.data?.detail ?? 'unknown error'}
                </div>
              )}

              <div className="grid gap-4 sm:grid-cols-4">
                <div className="sm:col-span-1">
                  <label className="mb-1 block text-xs font-medium uppercase tracking-wider text-gray-500">
                    Enabled
                  </label>
                  <button
                    type="button"
                    onClick={() => setForm((f) => ({ ...f, enabled: !merged.enabled }))}
                    className={
                      'flex h-10 w-full items-center justify-center rounded-lg border text-sm font-medium ' +
                      (merged.enabled
                        ? 'border-success-200 bg-success-50 text-success-700'
                        : 'border-gray-300 bg-gray-50 text-gray-600')
                    }
                  >
                    {merged.enabled ? 'Enabled' : 'Disabled'}
                  </button>
                </div>
                <div>
                  <label className="mb-1 block text-xs font-medium uppercase tracking-wider text-gray-500">
                    Hour (0–23)
                  </label>
                  <input
                    type="number"
                    min={0}
                    max={23}
                    value={merged.hour ?? 0}
                    onChange={(e) =>
                      setForm((f) => ({ ...f, hour: parseInt(e.target.value, 10) || 0 }))
                    }
                    className="h-10 w-full rounded-lg border border-gray-300 px-3 text-sm focus:border-primary-500 focus:outline-none focus:ring-1 focus:ring-primary-500"
                  />
                </div>
                <div>
                  <label className="mb-1 block text-xs font-medium uppercase tracking-wider text-gray-500">
                    Minute (0–59)
                  </label>
                  <input
                    type="number"
                    min={0}
                    max={59}
                    value={merged.minute ?? 0}
                    onChange={(e) =>
                      setForm((f) => ({ ...f, minute: parseInt(e.target.value, 10) || 0 }))
                    }
                    className="h-10 w-full rounded-lg border border-gray-300 px-3 text-sm focus:border-primary-500 focus:outline-none focus:ring-1 focus:ring-primary-500"
                  />
                </div>
                <div>
                  <label className="mb-1 block text-xs font-medium uppercase tracking-wider text-gray-500">
                    Retention (days)
                  </label>
                  <input
                    type="number"
                    min={1}
                    max={365}
                    value={merged.retention_days ?? 30}
                    onChange={(e) =>
                      setForm((f) => ({
                        ...f,
                        retention_days: parseInt(e.target.value, 10) || 30,
                      }))
                    }
                    className="h-10 w-full rounded-lg border border-gray-300 px-3 text-sm focus:border-primary-500 focus:outline-none focus:ring-1 focus:ring-primary-500"
                  />
                </div>
              </div>

              <div>
                <label className="mb-1 block text-xs font-medium uppercase tracking-wider text-gray-500">
                  Backup directory (leave blank to use the default)
                </label>
                <input
                  type="text"
                  value={merged.backup_directory ?? ''}
                  onChange={(e) =>
                    setForm((f) => ({ ...f, backup_directory: e.target.value }))
                  }
                  placeholder="/var/lib/finventory/backups"
                  className="h-10 w-full rounded-lg border border-gray-300 px-3 font-mono text-sm focus:border-primary-500 focus:outline-none focus:ring-1 focus:ring-primary-500"
                />
              </div>

              <div className="flex items-center justify-between text-xs text-gray-500">
                <div className="flex items-center gap-3">
                  <span className="flex items-center gap-1">
                    <HardDrive className="h-3.5 w-3.5" />
                    Daily at <strong>{formatTime12(merged.hour ?? 1, merged.minute ?? 0)} IST</strong>
                    {' '}with {merged.retention_days ?? 30}-day retention
                  </span>
                </div>
                <Button
                  size="sm"
                  disabled={Object.keys(form).length === 0 || updateMutation.isPending}
                  loading={updateMutation.isPending}
                  onClick={() => updateMutation.mutate(form)}
                >
                  <Save className="mr-1.5 h-4 w-4" />
                  Save schedule
                </Button>
              </div>
            </div>
          )}
        </Card>

        {/* Backups history */}
        <Card>
          <div className="mb-4">
            <CardTitle>Backup history</CardTitle>
            <p className="mt-1 text-sm text-gray-500">
              All backup attempts, newest first. Click <strong>Restore</strong> to overwrite the
              live database from a snapshot.
            </p>
          </div>

          {backupsLoading && (
            <div className="flex h-24 items-center justify-center">
              <Loader2 className="h-6 w-6 animate-spin text-primary-500" />
            </div>
          )}

          {backups && backups.length === 0 && (
            <p className="rounded-lg border border-dashed border-gray-300 p-8 text-center text-sm text-gray-500">
              No backups yet. Click <strong>Run backup now</strong> above to create your first one.
            </p>
          )}

          {backups && backups.length > 0 && (
            <div className="overflow-x-auto">
              <table className="w-full text-sm">
                <thead>
                  <tr className="border-b border-gray-200 text-left text-xs font-medium uppercase tracking-wider text-gray-500">
                    <th className="pb-2 pr-3">When</th>
                    <th className="pb-2 pr-3">File</th>
                    <th className="pb-2 pr-3">Size</th>
                    <th className="pb-2 pr-3">Trigger</th>
                    <th className="pb-2 pr-3">Status</th>
                    <th className="pb-2 text-right">Actions</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-gray-100">
                  {backups.map((b) => (
                    <tr key={b.id} className="align-top">
                      <td className="py-3 pr-3 text-gray-700 whitespace-nowrap">
                        {formatDateTime(b.created_at)}
                        {b.restored_at && (
                          <div className="mt-0.5 text-xs text-amber-700">
                            Restored {formatDateTime(b.restored_at)}
                          </div>
                        )}
                      </td>
                      <td className="py-3 pr-3 font-mono text-xs text-gray-600">
                        {b.file_name || '—'}
                        {b.notes && (
                          <div className="mt-0.5 text-xs italic text-gray-400">{b.notes}</div>
                        )}
                      </td>
                      <td className="py-3 pr-3 text-gray-700 whitespace-nowrap">
                        {formatBytes(b.file_size_bytes)}
                      </td>
                      <td className="py-3 pr-3">
                        <Badge variant={b.triggered_by === 'manual' ? 'info' : 'default'}>
                          {b.triggered_by}
                        </Badge>
                        {b.triggered_by_user_email && (
                          <div className="mt-0.5 text-xs text-gray-500">
                            by {b.triggered_by_user_email}
                          </div>
                        )}
                      </td>
                      <td className="py-3 pr-3">
                        {b.status === 'success' && (
                          <Badge variant="success">
                            <CheckCircle2 className="mr-1 inline h-3 w-3" />
                            Success
                          </Badge>
                        )}
                        {b.status === 'failed' && (
                          <Badge variant="danger">
                            <XCircle className="mr-1 inline h-3 w-3" />
                            Failed
                          </Badge>
                        )}
                        {b.status === 'pending' && (
                          <Badge variant="warning">
                            <Loader2 className="mr-1 inline h-3 w-3 animate-spin" />
                            Pending
                          </Badge>
                        )}
                        {b.error && (
                          <div className="mt-1 text-xs text-danger-700">{b.error}</div>
                        )}
                      </td>
                      <td className="py-3 text-right">
                        <div className="flex items-center justify-end gap-1">
                          {b.status === 'success' && b.file_exists && (
                            <a
                              href={adminApi.downloadBackupUrl(b.id)}
                              target="_blank"
                              rel="noreferrer"
                              className="rounded border border-gray-300 px-2 py-1 text-xs text-gray-700 hover:bg-gray-50"
                              title="Download"
                            >
                              <Download className="h-3.5 w-3.5" />
                            </a>
                          )}
                          {b.status === 'success' && b.file_exists && (
                            <button
                              type="button"
                              onClick={() => setRestoreTarget(b)}
                              className="rounded border border-amber-300 bg-amber-50 px-2 py-1 text-xs font-medium text-amber-700 hover:bg-amber-100"
                              title="Restore"
                            >
                              <RotateCcw className="h-3.5 w-3.5" />
                            </button>
                          )}
                          <button
                            type="button"
                            onClick={() => setDeleteTarget(b)}
                            className="rounded border border-gray-300 px-2 py-1 text-xs text-danger-600 hover:bg-danger-50"
                            title="Delete"
                          >
                            <Trash2 className="h-3.5 w-3.5" />
                          </button>
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </Card>
      </div>

      {/* Restore confirmation modal */}
      <Modal
        open={!!restoreTarget}
        onOpenChange={(open) => !open && setRestoreTarget(null)}
        title="Restore from this backup?"
        description={
          restoreTarget
            ? `This will OVERWRITE the live database with ${restoreTarget.file_name}. The current data will be replaced.`
            : ''
        }
      >
        <div className="space-y-4">
          <div className="rounded-lg bg-danger-50 px-4 py-3 text-sm text-danger-700">
            <AlertTriangle className="mr-1 inline h-4 w-4" />
            Restoring is irreversible. All data created since the backup will be lost. Active sessions may need to sign in again.
          </div>
          {restoreMutation.isError && (
            <div className="rounded-lg bg-danger-50 px-4 py-3 text-xs text-danger-700">
              {(restoreMutation.error as { response?: { data?: { detail?: string } } })?.response?.data?.detail ?? 'Restore failed.'}
            </div>
          )}
          <div className="flex justify-end gap-2">
            <Button variant="outline" onClick={() => setRestoreTarget(null)}>
              Cancel
            </Button>
            <Button
              variant="danger"
              loading={restoreMutation.isPending}
              onClick={() => restoreTarget && restoreMutation.mutate(restoreTarget.id)}
            >
              Yes, restore
            </Button>
          </div>
        </div>
      </Modal>

      {/* Delete confirmation modal */}
      <Modal
        open={!!deleteTarget}
        onOpenChange={(open) => !open && setDeleteTarget(null)}
        title="Delete this backup record?"
        description={
          deleteTarget
            ? `This will remove ${deleteTarget.file_name} from disk and from the history.`
            : ''
        }
      >
        <div className="space-y-4">
          {deleteMutation.isError && (
            <div className="rounded-lg bg-danger-50 px-4 py-3 text-xs text-danger-700">
              {(deleteMutation.error as { response?: { data?: { detail?: string } } })?.response?.data?.detail ?? 'Delete failed.'}
            </div>
          )}
          <div className="flex justify-end gap-2">
            <Button variant="outline" onClick={() => setDeleteTarget(null)}>
              Cancel
            </Button>
            <Button
              variant="danger"
              loading={deleteMutation.isPending}
              onClick={() => deleteTarget && deleteMutation.mutate(deleteTarget.id)}
            >
              Delete
            </Button>
          </div>
        </div>
      </Modal>
    </div>
  )
}
