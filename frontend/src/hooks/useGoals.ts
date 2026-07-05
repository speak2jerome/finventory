import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { queryKeys } from '@/lib/queryKeys.ts'
import { goalsApi } from '@/lib/api/endpoints/goals.ts'
import type { GoalCreateRequest } from '@/types/goal.ts'
import type { CreateGoalFromSeekRequest } from '@/types/goalSeek.ts'

export function useGoals(params?: Record<string, unknown>) {
  return useQuery({
    queryKey: queryKeys.goals.list(params),
    queryFn: () => goalsApi.list(params),
  })
}

export function useGoal(id: string) {
  return useQuery({
    queryKey: queryKeys.goals.detail(id),
    queryFn: () => goalsApi.get(id),
    enabled: !!id,
  })
}

export function useGoalProgress(id: string) {
  return useQuery({
    queryKey: queryKeys.goals.progress(id),
    queryFn: () => goalsApi.progress(id),
    enabled: !!id,
  })
}

export function useCreateGoal() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (data: GoalCreateRequest) => goalsApi.create(data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: queryKeys.goals.all })
    },
  })
}

export function useContributeToGoal() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: ({ id, amount, date }: { id: string; amount: string; date: string }) =>
      goalsApi.contribute(id, { amount, date }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: queryKeys.goals.all })
      queryClient.invalidateQueries({ queryKey: queryKeys.accounts.all })
      queryClient.invalidateQueries({ queryKey: queryKeys.transactions.all })
    },
  })
}

export function useAbandonGoal() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (id: string) => goalsApi.abandon(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: queryKeys.goals.all })
    },
  })
}

export function useCreateGoalFromSeek() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (data: CreateGoalFromSeekRequest) => goalsApi.createFromGoalSeek(data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: queryKeys.goals.all })
      queryClient.invalidateQueries({ queryKey: queryKeys.recurring.all })
    },
  })
}
