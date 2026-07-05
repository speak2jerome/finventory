import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { queryKeys } from '@/lib/queryKeys.ts'
import { liabilitiesApi } from '@/lib/api/endpoints/liabilities.ts'
import type { LiabilityCreateRequest, LiabilityPaymentRequest, CloseLiabilityRequest, RestructureLiabilityRequest, CCPaymentRequest, CreateCCEMIRequest } from '@/types/liability.ts'

export function useLiabilities(params?: Record<string, unknown>) {
  return useQuery({
    queryKey: queryKeys.liabilities.list(params),
    queryFn: () => liabilitiesApi.list(params),
  })
}

export function useLiability(id: string) {
  return useQuery({
    queryKey: queryKeys.liabilities.detail(id),
    queryFn: () => liabilitiesApi.get(id),
    enabled: !!id,
  })
}

export function useDebtSummary() {
  return useQuery({
    queryKey: queryKeys.liabilities.debtSummary(),
    queryFn: () => liabilitiesApi.debtSummary(),
  })
}

export function usePayoffProjection(id: string) {
  return useQuery({
    queryKey: [...queryKeys.liabilities.detail(id), 'payoff'],
    queryFn: () => liabilitiesApi.payoffProjection(id),
    enabled: !!id,
  })
}

export function useLiabilityPayments(liabilityId: string) {
  return useQuery({
    queryKey: [...queryKeys.liabilities.all, liabilityId, 'payments'],
    queryFn: () => liabilitiesApi.getPayments(liabilityId),
    enabled: !!liabilityId,
  })
}

export function useLiabilityCalculations(liabilityId: string) {
  return useQuery({
    queryKey: [...queryKeys.liabilities.all, liabilityId, 'calculations'],
    queryFn: () => liabilitiesApi.calculations(liabilityId),
    enabled: !!liabilityId,
  })
}

export function useCreateLiability() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (data: LiabilityCreateRequest) => liabilitiesApi.create(data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: queryKeys.liabilities.all })
    },
  })
}

export function useRecordPayment() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: ({ id, data }: { id: string; data: LiabilityPaymentRequest }) =>
      liabilitiesApi.recordPayment(id, data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: queryKeys.liabilities.all })
      queryClient.invalidateQueries({ queryKey: queryKeys.accounts.all })
      queryClient.invalidateQueries({ queryKey: queryKeys.transactions.all })
    },
  })
}

export function useRestructureLiability() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: ({ id, data }: { id: string; data: RestructureLiabilityRequest }) =>
      liabilitiesApi.restructure(id, data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['liabilities'] })
      queryClient.invalidateQueries({ queryKey: ['recurring'] })
    },
  })
}

export function useCloseLiability() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: ({ id, data }: { id: string; data: CloseLiabilityRequest }) =>
      liabilitiesApi.close(id, data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['liabilities'] })
      queryClient.invalidateQueries({ queryKey: ['recurring'] })
    },
  })
}

export function useLiabilityGoalSeekScenarios(liabilityId: string) {
  return useQuery({
    queryKey: [...queryKeys.liabilities.all, liabilityId, 'goal-seek-scenarios'],
    queryFn: () => liabilitiesApi.goalSeekScenarios(liabilityId),
    enabled: !!liabilityId,
  })
}

export function useLiabilityGoalSeek() {
  return useMutation({
    mutationFn: ({ id, data }: { id: string; data: { scenario: string; params: Record<string, unknown> } }) =>
      liabilitiesApi.goalSeek(id, data),
  })
}

export function useForeclosureCharges(liabilityId: string, enabled: boolean = false) {
  return useQuery({
    queryKey: [...queryKeys.liabilities.all, liabilityId, 'foreclosure-charges'],
    queryFn: () => liabilitiesApi.foreclosureCharges(liabilityId),
    enabled: enabled && !!liabilityId,
  })
}

export function useCCStatements(liabilityId: string) {
  return useQuery({
    queryKey: [...queryKeys.liabilities.all, liabilityId, 'cc-statements'],
    queryFn: () => liabilitiesApi.ccStatements(liabilityId),
    enabled: !!liabilityId,
  })
}

export function useGenerateCCStatement() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (id: string) => liabilitiesApi.generateCCStatement(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: queryKeys.liabilities.all })
    },
  })
}

export function useCCPayment() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: ({ id, data }: { id: string; data: CCPaymentRequest }) =>
      liabilitiesApi.ccPayment(id, data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: queryKeys.liabilities.all })
    },
  })
}

export function useCCEmis(liabilityId: string) {
  return useQuery({
    queryKey: [...queryKeys.liabilities.all, liabilityId, 'cc-emis'],
    queryFn: () => liabilitiesApi.ccEmis(liabilityId),
    enabled: !!liabilityId,
  })
}

export function useRepaymentSchedule(liabilityId: string, enabled: boolean = false, overrides?: Record<string, unknown>) {
  return useQuery({
    queryKey: [...queryKeys.liabilities.all, liabilityId, 'repayment-schedule', overrides],
    queryFn: () => liabilitiesApi.repaymentSchedule(liabilityId, overrides),
    enabled: enabled && !!liabilityId,
  })
}

export function useCreateCCEmi() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: ({ id, data }: { id: string; data: CreateCCEMIRequest }) =>
      liabilitiesApi.createCCEmi(id, data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: queryKeys.liabilities.all })
    },
  })
}
