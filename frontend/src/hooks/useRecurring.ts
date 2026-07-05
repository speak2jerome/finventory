import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { queryKeys } from '@/lib/queryKeys.ts'
import { recurringApi } from '@/lib/api/endpoints/recurring.ts'
import type { RecurringRuleCreateRequest, ApproveInstanceRequest, TaxIntegrationRequest } from '@/types/recurring.ts'

export function useRecurringRules(params?: Record<string, unknown>) {
  return useQuery({
    queryKey: queryKeys.recurring.list(params),
    queryFn: () => recurringApi.list(params),
  })
}

export function useRecurringRule(id: string) {
  return useQuery({
    queryKey: queryKeys.recurring.detail(id),
    queryFn: () => recurringApi.get(id),
    enabled: !!id,
  })
}

export function useCreateRecurringRule() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (data: RecurringRuleCreateRequest) => recurringApi.create(data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: queryKeys.recurring.all })
    },
  })
}

export function useUpcomingInstances() {
  return useQuery({
    queryKey: queryKeys.recurring.instances.upcoming(),
    queryFn: () => recurringApi.upcomingInstances(),
  })
}

export function useApproveInstance() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: ({ id, data }: { id: string; data?: ApproveInstanceRequest }) =>
      recurringApi.approveInstance(id, data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: queryKeys.recurring.instances.all })
      queryClient.invalidateQueries({ queryKey: queryKeys.transactions.all })
      queryClient.invalidateQueries({ queryKey: queryKeys.accounts.all })
    },
  })
}

export function useSkipInstance() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: ({ id, reason }: { id: string; reason?: string }) =>
      recurringApi.skipInstance(id, reason),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: queryKeys.recurring.instances.all })
    },
  })
}

export function usePauseRule() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: ({ id, paused_until }: { id: string; paused_until?: string }) =>
      recurringApi.pause(id, paused_until ? { paused_until } : undefined),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: queryKeys.recurring.all })
    },
  })
}

export function useResumeRule() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: ({ id, include_current_month }: { id: string; include_current_month?: boolean }) =>
      recurringApi.resume(id, include_current_month !== undefined ? { include_current_month } : undefined),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: queryKeys.recurring.all })
    },
  })
}

export function useCancelRule() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (id: string) => recurringApi.cancel(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: queryKeys.recurring.all })
    },
  })
}

export function useTaxIntegration() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (data: TaxIntegrationRequest) => recurringApi.taxIntegration(data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: queryKeys.recurring.all })
    },
  })
}

export function useGenerateRecurring() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (daysAhead?: number) => recurringApi.generate(daysAhead),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: queryKeys.recurring.instances.all })
    },
  })
}
