import apiClient from '../client.ts'
import type { PaginatedResponse } from '@/types/common.ts'
import type {
  Liability,
  LiabilityCreateRequest,
  LiabilityPayment,
  LiabilityPaymentRequest,
  PayoffProjection,
  DebtSummary,
  CloseLiabilityRequest,
  RestructureLiabilityRequest,
  ForeclosureCharges,
  CCPaymentRequest,
  CreateCCEMIRequest,
} from '@/types/liability.ts'

export const liabilitiesApi = {
  list: (params?: Record<string, unknown>) =>
    apiClient.get<PaginatedResponse<Liability>>('/liabilities/', { params }).then((r) => r.data),

  get: (id: string) =>
    apiClient.get<Liability>(`/liabilities/${id}/`).then((r) => r.data),

  create: (data: LiabilityCreateRequest) =>
    apiClient.post<Liability>('/liabilities/', data).then((r) => r.data),

  update: (id: string, data: Partial<LiabilityCreateRequest>) =>
    apiClient.patch<Liability>(`/liabilities/${id}/`, data).then((r) => r.data),

  delete: (id: string) =>
    apiClient.delete(`/liabilities/${id}/`).then((r) => r.data),

  recordPayment: (id: string, data: LiabilityPaymentRequest) =>
    apiClient.post<LiabilityPayment>(`/liabilities/${id}/payment/`, data).then((r) => r.data),

  getPayments: (id: string) =>
    apiClient.get<LiabilityPayment[]>(`/liabilities/${id}/payments/`).then((r) => r.data),

  payoffProjection: (id: string) =>
    apiClient.get<PayoffProjection>(`/liabilities/${id}/payoff-projection/`).then((r) => r.data),

  debtSummary: () =>
    apiClient.get<DebtSummary>('/liabilities/debt-summary/').then((r) => r.data),

  close: (id: string, data: CloseLiabilityRequest) =>
    apiClient.post<Liability>(`/liabilities/${id}/close/`, data).then((r) => r.data),

  restructure: (id: string, data: RestructureLiabilityRequest) =>
    apiClient.post<Liability>(`/liabilities/${id}/restructure/`, data).then((r) => r.data),

  calculations: (id: string) =>
    apiClient.get(`/liabilities/${id}/calculations/`).then((r) => r.data),

  goalSeekScenarios: (id: string) =>
    apiClient.get(`/liabilities/${id}/goal-seek/scenarios/`).then((r) => r.data),

  goalSeek: (id: string, data: { scenario: string; params: Record<string, unknown> }) =>
    apiClient.post(`/liabilities/${id}/goal-seek/`, data).then((r) => r.data),

  foreclosureCharges: (id: string) =>
    apiClient.get<ForeclosureCharges>(`/liabilities/${id}/foreclosure-charges/`).then((r) => r.data),

  ccStatements: (id: string) =>
    apiClient.get(`/liabilities/${id}/cc-statements/`).then((r) => r.data),

  generateCCStatement: (id: string) =>
    apiClient.post(`/liabilities/${id}/cc-statements/generate/`).then((r) => r.data),

  ccPayment: (id: string, data: CCPaymentRequest) =>
    apiClient.post<LiabilityPayment>(`/liabilities/${id}/cc-payment/`, data).then((r) => r.data),

  ccEmis: (id: string) =>
    apiClient.get(`/liabilities/${id}/cc-emis/`).then((r) => r.data),

  createCCEmi: (id: string, data: CreateCCEMIRequest) =>
    apiClient.post(`/liabilities/${id}/cc-emis/create/`, data).then((r) => r.data),

  repaymentSchedule: (id: string, overrides?: Record<string, unknown>) =>
    apiClient.get(`/liabilities/${id}/repayment-schedule/`, { params: overrides }).then((r) => r.data),

  simulate: (id: string, timelineChanges: Record<string, unknown>[]) =>
    apiClient.post(`/liabilities/${id}/simulate/`, { timeline_changes: timelineChanges }).then((r) => r.data),
}
