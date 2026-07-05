import apiClient from '../client.ts'
import type { PaginatedResponse } from '@/types/common.ts'
import type {
  InvestmentHolding,
  InvestmentHoldingCreateRequest,
  InvestmentTransaction,
  InvestmentBuyRequest,
  InvestmentSellRequest,
  PortfolioSummary,
  CloseHoldingRequest,
  RestructureHoldingRequest,
} from '@/types/investment.ts'

export const investmentsApi = {
  list: (params?: Record<string, unknown>) =>
    apiClient.get<PaginatedResponse<InvestmentHolding>>('/investments/holdings/', { params }).then((r) => r.data),

  get: (id: string) =>
    apiClient.get<InvestmentHolding>(`/investments/holdings/${id}/`).then((r) => r.data),

  create: (data: InvestmentHoldingCreateRequest) =>
    apiClient.post<InvestmentHolding>('/investments/holdings/', data).then((r) => r.data),

  update: (id: string, data: Partial<InvestmentHoldingCreateRequest>) =>
    apiClient.patch<InvestmentHolding>(`/investments/holdings/${id}/`, data).then((r) => r.data),

  delete: (id: string) =>
    apiClient.delete(`/investments/holdings/${id}/`).then((r) => r.data),

  buy: (id: string, data: InvestmentBuyRequest) =>
    apiClient.post(`/investments/holdings/${id}/buy/`, data).then((r) => r.data),

  sell: (id: string, data: InvestmentSellRequest) =>
    apiClient.post(`/investments/holdings/${id}/sell/`, data).then((r) => r.data),

  dividend: (id: string, data: { amount: string; date: string }) =>
    apiClient.post(`/investments/holdings/${id}/dividend/`, data).then((r) => r.data),

  transactions: (holdingId: string) =>
    apiClient.get<InvestmentTransaction[]>(`/investments/holdings/${holdingId}/transactions/`).then((r) => r.data),

  portfolioSummary: () =>
    apiClient.get<PortfolioSummary>('/investments/portfolio-summary/').then((r) => r.data),

  close: (id: string, data: CloseHoldingRequest) =>
    apiClient.post<InvestmentHolding>(`/investments/holdings/${id}/close/`, data).then((r) => r.data),

  restructure: (id: string, data: RestructureHoldingRequest) =>
    apiClient.post<InvestmentHolding>(`/investments/holdings/${id}/restructure/`, data).then((r) => r.data),

  calculations: (id: string) =>
    apiClient.get(`/investments/holdings/${id}/calculations/`).then((r) => r.data),

  goalSeekScenarios: (id: string) =>
    apiClient.get(`/investments/holdings/${id}/goal-seek/scenarios/`).then((r) => r.data),

  goalSeek: (id: string, data: { scenario: string; params: Record<string, unknown> }) =>
    apiClient.post(`/investments/holdings/${id}/goal-seek/`, data).then((r) => r.data),

  investmentSchedule: (id: string, overrides?: Record<string, unknown>) =>
    apiClient.get(`/investments/holdings/${id}/investment-schedule/`, { params: overrides }).then((r) => r.data),

  simulate: (id: string, timelineChanges: Record<string, unknown>[]) =>
    apiClient.post(`/investments/holdings/${id}/simulate/`, { timeline_changes: timelineChanges }).then((r) => r.data),
}
