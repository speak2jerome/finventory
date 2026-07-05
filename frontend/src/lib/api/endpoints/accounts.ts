import apiClient from '../client.ts'
import type { PaginatedResponse } from '@/types/common.ts'
import type { Account, AccountCreateRequest, AccountUpdateRequest } from '@/types/account.ts'

export const accountsApi = {
  list: (params?: Record<string, unknown>) =>
    apiClient.get<PaginatedResponse<Account>>('/accounts/', { params }).then((r) => r.data),

  get: (id: string) =>
    apiClient.get<Account>(`/accounts/${id}/`).then((r) => r.data),

  create: (data: AccountCreateRequest) =>
    apiClient.post<Account>('/accounts/', data).then((r) => r.data),

  update: (id: string, data: AccountUpdateRequest) =>
    apiClient.patch<Account>(`/accounts/${id}/`, data).then((r) => r.data),

  delete: (id: string) =>
    apiClient.delete(`/accounts/${id}/`).then((r) => r.data),

  recalculate: (id: string) =>
    apiClient.post(`/accounts/${id}/recalculate/`).then((r) => r.data),
}
