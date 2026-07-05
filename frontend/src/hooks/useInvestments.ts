import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { queryKeys } from '@/lib/queryKeys.ts'
import { investmentsApi } from '@/lib/api/endpoints/investments.ts'
import type {
  InvestmentHoldingCreateRequest,
  InvestmentBuyRequest,
  InvestmentSellRequest,
  CloseHoldingRequest,
  RestructureHoldingRequest,
} from '@/types/investment.ts'

export function useInvestmentHoldings(params?: Record<string, unknown>) {
  return useQuery({
    queryKey: queryKeys.investments.list(params),
    queryFn: () => investmentsApi.list(params),
  })
}

export function useInvestmentHolding(id: string) {
  return useQuery({
    queryKey: queryKeys.investments.detail(id),
    queryFn: () => investmentsApi.get(id),
    enabled: !!id,
  })
}

export function usePortfolioSummary() {
  return useQuery({
    queryKey: queryKeys.investments.portfolio(),
    queryFn: () => investmentsApi.portfolioSummary(),
  })
}

export function useCreateHolding() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (data: InvestmentHoldingCreateRequest) => investmentsApi.create(data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: queryKeys.investments.all })
    },
  })
}

export function useRecordBuy() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: ({ id, data }: { id: string; data: InvestmentBuyRequest }) => investmentsApi.buy(id, data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: queryKeys.investments.all })
      queryClient.invalidateQueries({ queryKey: queryKeys.accounts.all })
      queryClient.invalidateQueries({ queryKey: queryKeys.transactions.all })
    },
  })
}

export function useRecordSell() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: ({ id, data }: { id: string; data: InvestmentSellRequest }) => investmentsApi.sell(id, data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: queryKeys.investments.all })
      queryClient.invalidateQueries({ queryKey: queryKeys.accounts.all })
      queryClient.invalidateQueries({ queryKey: queryKeys.transactions.all })
    },
  })
}

export function useHoldingTransactions(holdingId: string) {
  return useQuery({
    queryKey: [...queryKeys.investments.all, holdingId, 'transactions'],
    queryFn: () => investmentsApi.transactions(holdingId),
    enabled: !!holdingId,
  })
}

export function useHoldingCalculations(holdingId: string) {
  return useQuery({
    queryKey: [...queryKeys.investments.all, holdingId, 'calculations'],
    queryFn: () => investmentsApi.calculations(holdingId),
    enabled: !!holdingId,
  })
}

export function useRestructureHolding() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: ({ id, data }: { id: string; data: RestructureHoldingRequest }) =>
      investmentsApi.restructure(id, data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['investments'] })
      queryClient.invalidateQueries({ queryKey: ['recurring'] })
    },
  })
}

export function useCloseHolding() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: ({ id, data }: { id: string; data: CloseHoldingRequest }) =>
      investmentsApi.close(id, data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['investments'] })
      queryClient.invalidateQueries({ queryKey: ['recurring'] })
    },
  })
}

export function useInvestmentGoalSeekScenarios(holdingId: string) {
  return useQuery({
    queryKey: [...queryKeys.investments.all, holdingId, 'goal-seek-scenarios'],
    queryFn: () => investmentsApi.goalSeekScenarios(holdingId),
    enabled: !!holdingId,
  })
}

export function useInvestmentGoalSeek() {
  return useMutation({
    mutationFn: ({ id, data }: { id: string; data: { scenario: string; params: Record<string, unknown> } }) =>
      investmentsApi.goalSeek(id, data),
  })
}

export function useInvestmentSchedule(holdingId: string, enabled: boolean = false, overrides?: Record<string, unknown>) {
  return useQuery({
    queryKey: [...queryKeys.investments.all, holdingId, 'investment-schedule', overrides],
    queryFn: () => investmentsApi.investmentSchedule(holdingId, overrides),
    enabled: enabled && !!holdingId,
  })
}
