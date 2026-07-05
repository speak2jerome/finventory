import { useQuery } from '@tanstack/react-query'
import { queryKeys } from '@/lib/queryKeys.ts'
import { categoriesApi } from '@/lib/api/endpoints/categories.ts'

export function useCategories(params?: Record<string, unknown>) {
  return useQuery({
    queryKey: queryKeys.categories.list(params),
    queryFn: () => categoriesApi.list({ ...params, page_size: 100 }),
  })
}

export function useCategoryTree() {
  return useQuery({
    queryKey: queryKeys.categories.tree(),
    queryFn: () => categoriesApi.tree(),
  })
}
