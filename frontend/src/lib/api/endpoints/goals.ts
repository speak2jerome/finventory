import apiClient from '../client.ts'
import type { PaginatedResponse } from '@/types/common.ts'
import type { Goal, GoalCreateRequest, GoalContribution, GoalProgress } from '@/types/goal.ts'
import type { CreateGoalFromSeekRequest } from '@/types/goalSeek.ts'

export const goalsApi = {
  list: (params?: Record<string, unknown>) =>
    apiClient.get<PaginatedResponse<Goal>>('/goals/', { params }).then((r) => r.data),

  get: (id: string) =>
    apiClient.get<Goal>(`/goals/${id}/`).then((r) => r.data),

  create: (data: GoalCreateRequest) =>
    apiClient.post<Goal>('/goals/', data).then((r) => r.data),

  update: (id: string, data: Partial<GoalCreateRequest>) =>
    apiClient.patch<Goal>(`/goals/${id}/`, data).then((r) => r.data),

  delete: (id: string) =>
    apiClient.delete(`/goals/${id}/`).then((r) => r.data),

  contribute: (id: string, data: { amount: string; date: string }) =>
    apiClient.post(`/goals/${id}/contribute/`, data).then((r) => r.data),

  contributions: (id: string) =>
    apiClient.get<GoalContribution[]>(`/goals/${id}/contributions/`).then((r) => r.data),

  progress: (id: string) =>
    apiClient.get<GoalProgress>(`/goals/${id}/progress/`).then((r) => r.data),

  abandon: (id: string) =>
    apiClient.post(`/goals/${id}/abandon/`).then((r) => r.data),

  createFromGoalSeek: (data: CreateGoalFromSeekRequest) =>
    apiClient.post('/goals/from-goal-seek/', data).then((r) => r.data),
}
