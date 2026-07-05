import apiClient from '../client.ts'
import type { PaginatedResponse } from '@/types/common.ts'
import type {
  Transaction,
  TransactionCreateRequest,
  TransactionUpdateRequest,
  TransactionSummary,
  TransactionFilters,
} from '@/types/transaction.ts'

export const transactionsApi = {
  list: (filters?: TransactionFilters) =>
    apiClient.get<PaginatedResponse<Transaction>>('/transactions/', { params: filters }).then((r) => r.data),

  get: (id: string) =>
    apiClient.get<Transaction>(`/transactions/${id}/`).then((r) => r.data),

  create: (data: TransactionCreateRequest) =>
    apiClient.post<Transaction>('/transactions/', data).then((r) => r.data),

  update: (id: string, data: TransactionUpdateRequest) =>
    apiClient.patch<Transaction>(`/transactions/${id}/`, data).then((r) => r.data),

  void: (id: string) =>
    apiClient.post(`/transactions/${id}/void/`).then((r) => r.data),

  summary: (params?: Record<string, unknown>) =>
    apiClient.get<TransactionSummary>('/transactions/summary/', { params }).then((r) => r.data),
}
