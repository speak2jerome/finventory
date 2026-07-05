import type { UUID } from './common.ts'

export type CategoryType = 'income' | 'expense'

export interface Category {
  id: UUID
  name: string
  category_type: CategoryType
  parent: UUID | null
  icon: string
  color: string
  is_system: boolean
  sort_order: number
  children?: Category[]
}

export interface CategoryCreateRequest {
  name: string
  category_type: CategoryType
  parent?: UUID
  icon?: string
  color?: string
}
