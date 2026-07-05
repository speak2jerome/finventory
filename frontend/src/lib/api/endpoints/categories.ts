import apiClient from '../client.ts'
import type { PaginatedResponse } from '@/types/common.ts'
import type { Category, CategoryCreateRequest } from '@/types/category.ts'

export const categoriesApi = {
  list: (params?: Record<string, unknown>) =>
    apiClient.get<PaginatedResponse<Category>>('/categories/', { params }).then((r) => r.data),

  get: (id: string) =>
    apiClient.get<Category>(`/categories/${id}/`).then((r) => r.data),

  create: (data: CategoryCreateRequest) =>
    apiClient.post<Category>('/categories/', data).then((r) => r.data),

  update: (id: string, data: Partial<CategoryCreateRequest>) =>
    apiClient.patch<Category>(`/categories/${id}/`, data).then((r) => r.data),

  delete: (id: string) =>
    apiClient.delete(`/categories/${id}/`).then((r) => r.data),

  tree: () =>
    apiClient.get<Category[]>('/categories/tree/').then((r) => r.data),

  suggestEmoji: (name: string, type: string) =>
    apiClient.get<{ emoji: string }>('/categories/suggest-emoji/', { params: { name, type } }).then((r) => r.data),
}
