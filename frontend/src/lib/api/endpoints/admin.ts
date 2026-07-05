import apiClient from '../client.ts'
import type { PaginatedResponse } from '@/types/common.ts'
import type { PlatformStats, AdminUser, AuditLog } from '@/types/admin.ts'

export const adminApi = {
  dashboard: () =>
    apiClient.get<PlatformStats>('/admin/dashboard/').then((r) => r.data),

  listUsers: (params?: Record<string, unknown>) =>
    apiClient.get<PaginatedResponse<AdminUser>>('/admin/users/', { params }).then((r) => r.data),

  getUser: (id: string) =>
    apiClient.get<AdminUser>(`/admin/users/${id}/`).then((r) => r.data),

  listAuditLogs: (params?: Record<string, unknown>) =>
    apiClient.get<PaginatedResponse<AuditLog>>('/audit/', { params }).then((r) => r.data),

  entityAuditLogs: (entityType: string, entityId: string) =>
    apiClient.get<AuditLog[]>(`/audit/entity/${entityType}/${entityId}/`).then((r) => r.data),

  createUser: (data: { email: string; first_name?: string; last_name?: string; user_group?: string }) =>
    apiClient.post('/admin/users/create/', data).then((r) => r.data),

  updateUser: (id: string, data: { is_active?: boolean; user_group?: string | null }) =>
    apiClient.patch(`/admin/users/${id}/update/`, data).then((r) => r.data),

  resetPassword: (id: string) =>
    apiClient.post(`/admin/users/${id}/reset-password/`).then((r) => r.data),

  getUserOverview: (id: string) =>
    apiClient.get(`/admin/users/${id}/overview/`).then((r) => r.data),

  getUserSessions: (id: string) =>
    apiClient.get(`/admin/users/${id}/sessions/`).then((r) => r.data),

  listGroups: () =>
    apiClient.get('/admin/groups/').then((r) => r.data),

  getGroup: (id: string) =>
    apiClient.get(`/admin/groups/${id}/`).then((r) => r.data),

  updateGroup: (
    id: string,
    data: {
      name?: string
      description?: string
      priority?: number
      feature_ids?: string[]
    },
  ) => apiClient.patch(`/admin/groups/${id}/`, data).then((r) => r.data),

  createGroup: (data: {
    name: string
    // slug is now optional — backend auto-derives from name when omitted.
    slug?: string
    description?: string
    feature_ids?: string[]
    priority?: number
  }) => apiClient.post('/admin/groups/create/', data).then((r) => r.data),

  listFeatures: () =>
    apiClient.get('/admin/features/').then((r) => r.data),

  // -------------------------------------------------------------- dbops
  // Daily backup schedule + backup history.

  getBackupSchedule: () =>
    apiClient.get('/admin/dbops/schedule/').then((r) => r.data),

  updateBackupSchedule: (data: {
    enabled?: boolean
    hour?: number
    minute?: number
    retention_days?: number
    backup_directory?: string
  }) => apiClient.patch('/admin/dbops/schedule/', data).then((r) => r.data),

  listBackups: () =>
    apiClient.get('/admin/dbops/backups/').then((r) => r.data),

  createBackup: (data?: { notes?: string }) =>
    apiClient.post('/admin/dbops/backups/create/', data ?? {}).then((r) => r.data),

  deleteBackup: (id: string) =>
    apiClient.delete(`/admin/dbops/backups/${id}/`).then((r) => r.data),

  restoreBackup: (id: string) =>
    apiClient.post(`/admin/dbops/backups/${id}/restore/`).then((r) => r.data),

  downloadBackupUrl: (id: string) => `/api/v1/admin/dbops/backups/${id}/download/`,

  // -------------------------------------------------------- db console
  // OTP-gated read-only DB query console. The session token returned by
  // confirmDBConsoleAccess() must be sent in the X-DB-Console-Token
  // header for every subsequent schema/query/history call.

  requestDBConsoleAccess: () =>
    apiClient
      .post<{ detail: string; ttl_minutes: number }>('/admin/db-console/request-access/')
      .then((r) => r.data),

  confirmDBConsoleAccess: (data: { otp: string }) =>
    apiClient
      .post<{ client_token: string; ttl_hours: number }>(
        '/admin/db-console/confirm-access/',
        data,
      )
      .then((r) => r.data),

  revokeDBConsoleAccess: (clientToken: string) =>
    apiClient
      .post('/admin/db-console/revoke/', null, {
        headers: { 'X-DB-Console-Token': clientToken },
      })
      .then((r) => r.data),

  getDBConsoleSchema: (clientToken: string) =>
    apiClient
      .get<{ tables: Record<string, string[]> }>('/admin/db-console/schema/', {
        headers: { 'X-DB-Console-Token': clientToken },
      })
      .then((r) => r.data),

  runDBConsoleQuery: (
    clientToken: string,
    data: { sql: string; page?: number; page_size?: number },
  ) =>
    apiClient
      .post<{
        columns: string[]
        rows: unknown[][]
        row_count: number
        page: number
        page_size: number
        duration_ms: number
        truncated: boolean
      }>('/admin/db-console/query/', data, {
        headers: { 'X-DB-Console-Token': clientToken },
      })
      .then((r) => r.data),

  getDBConsoleHistory: (clientToken: string) =>
    apiClient
      .get<{
        queries: Array<{
          id: string
          sql: string
          status: 'success' | 'error' | 'blocked'
          error: string
          row_count: number
          duration_ms: number
          truncated: boolean
          executed_at: string
        }>
      }>('/admin/db-console/history/', {
        headers: { 'X-DB-Console-Token': clientToken },
      })
      .then((r) => r.data),
}
