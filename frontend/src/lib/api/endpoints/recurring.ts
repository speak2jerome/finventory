import apiClient from '../client.ts'
import type { PaginatedResponse } from '@/types/common.ts'
import type {
  RecurringRule,
  RecurringRuleCreateRequest,
  RecurringInstance,
  ApproveInstanceRequest,
  TaxIntegrationRequest,
  TaxIntegrationResponse,
} from '@/types/recurring.ts'

export const recurringApi = {
  list: (params?: Record<string, unknown>) =>
    apiClient.get<PaginatedResponse<RecurringRule>>('/recurring/', { params }).then((r) => r.data),

  get: (id: string) =>
    apiClient.get<RecurringRule>(`/recurring/${id}/`).then((r) => r.data),

  create: (data: RecurringRuleCreateRequest) =>
    apiClient.post<RecurringRule>('/recurring/', data).then((r) => r.data),

  update: (id: string, data: Partial<RecurringRuleCreateRequest>) =>
    apiClient.patch<RecurringRule>(`/recurring/${id}/`, data).then((r) => r.data),

  delete: (id: string) =>
    apiClient.delete(`/recurring/${id}/`).then((r) => r.data),

  pause: (id: string, data?: { paused_until?: string }) =>
    apiClient.post<RecurringRule>(`/recurring/${id}/pause/`, data).then((r) => r.data),

  resume: (id: string, data?: { include_current_month?: boolean }) =>
    apiClient.post<RecurringRule>(`/recurring/${id}/resume/`, data).then((r) => r.data),

  cancel: (id: string) =>
    apiClient.post(`/recurring/${id}/cancel/`).then((r) => r.data),

  generate: (daysAhead?: number) =>
    apiClient.post('/recurring/generate/', { days_ahead: daysAhead }).then((r) => r.data),

  // Instances
  upcomingInstances: () =>
    apiClient.get<PaginatedResponse<RecurringInstance>>('/recurring/instances/upcoming/').then((r) => r.data.results),

  approveInstance: (id: string, data?: ApproveInstanceRequest) =>
    apiClient.post(`/recurring/instances/${id}/approve/`, data).then((r) => r.data),

  skipInstance: (id: string, reason?: string) =>
    apiClient.post(`/recurring/instances/${id}/skip/`, { reason }).then((r) => r.data),

  taxIntegration: (data: TaxIntegrationRequest) =>
    apiClient.post<TaxIntegrationResponse>('/recurring/tax-integration/', data).then((r) => r.data),
}
