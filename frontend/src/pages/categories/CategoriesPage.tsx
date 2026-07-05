import { useState, useEffect, useRef, useCallback } from 'react'
import { Plus, Tags } from 'lucide-react'
import { Button } from '@/components/ui/Button.tsx'
import { Input } from '@/components/ui/Input.tsx'
import { Select } from '@/components/ui/Select.tsx'
import { Card, CardHeader, CardTitle } from '@/components/ui/Card.tsx'
import { Badge } from '@/components/ui/Badge.tsx'
import { Modal } from '@/components/ui/Modal.tsx'
import { Skeleton } from '@/components/ui/Skeleton.tsx'
import { EmptyState } from '@/components/ui/EmptyState.tsx'
import { useCategories } from '@/hooks/useCategories.ts'
import { useMutation, useQueryClient } from '@tanstack/react-query'
import { queryKeys } from '@/lib/queryKeys.ts'
import { categoriesApi } from '@/lib/api/endpoints/categories.ts'
import type { Category, CategoryType } from '@/types/category.ts'

function CategoryItem({ category, depth = 0 }: { category: Category; depth?: number }) {
  return (
    <>
      <div
        className="flex items-center justify-between rounded-lg border border-gray-100 p-3 hover:bg-gray-50"
        style={{ marginLeft: depth * 24 }}
      >
        <div className="flex items-center gap-2">
          {category.icon && <span>{category.icon}</span>}
          <span className="text-sm font-medium text-gray-900">{category.name}</span>
          {category.is_system && <Badge variant="info">System</Badge>}
        </div>
        <Badge variant={category.category_type === 'income' ? 'success' : 'danger'}>
          {category.category_type}
        </Badge>
      </div>
      {category.children?.map((child) => (
        <CategoryItem key={child.id} category={child} depth={depth + 1} />
      ))}
    </>
  )
}

export function CategoriesPage() {
  const { data: categories, isLoading } = useCategories({ page_size: 200 })
  const queryClient = useQueryClient()
  const [modalOpen, setModalOpen] = useState(false)
  const [form, setForm] = useState({ name: '', category_type: 'expense' as CategoryType, icon: '' })
  const [suggestedEmoji, setSuggestedEmoji] = useState('')
  const debounceTimer = useRef<ReturnType<typeof setTimeout> | null>(null)

  const fetchSuggestedEmoji = useCallback((name: string, type: string) => {
    if (debounceTimer.current) clearTimeout(debounceTimer.current)
    if (!name.trim()) {
      setSuggestedEmoji('')
      return
    }
    debounceTimer.current = setTimeout(async () => {
      try {
        const { emoji } = await categoriesApi.suggestEmoji(name, type)
        setSuggestedEmoji(emoji)
      } catch {
        setSuggestedEmoji('')
      }
    }, 300)
  }, [])

  useEffect(() => {
    fetchSuggestedEmoji(form.name, form.category_type)
  }, [form.name, form.category_type, fetchSuggestedEmoji])

  useEffect(() => {
    return () => { if (debounceTimer.current) clearTimeout(debounceTimer.current) }
  }, [])

  const createMutation = useMutation({
    mutationFn: () => categoriesApi.create({ name: form.name, category_type: form.category_type, icon: form.icon || undefined }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: queryKeys.categories.all })
      setModalOpen(false)
      setForm({ name: '', category_type: 'expense', icon: '' })
      setSuggestedEmoji('')
    },
  })

  const allCategories = categories?.results ?? []
  const incomeCategories = allCategories.filter((c) => c.category_type === 'income')
  const expenseCategories = allCategories.filter((c) => c.category_type === 'expense')

  return (
    <div className="page-container">
      <div className="page-header flex items-center justify-between">
        <div>
          <h1 className="page-title">Categories</h1>
          <p className="page-description">Organize your income and expenses</p>
        </div>
        <Button onClick={() => setModalOpen(true)}>
          <Plus className="h-4 w-4" />
          Add Category
        </Button>
      </div>

      {isLoading ? (
        <div className="space-y-2">
          {Array.from({ length: 8 }).map((_, i) => <Skeleton key={i} className="h-12 rounded-lg" />)}
        </div>
      ) : allCategories.length === 0 ? (
        <EmptyState icon={<Tags className="h-12 w-12" />} title="No categories" description="Categories help you organize transactions" />
      ) : (
        <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
          <Card>
            <CardHeader>
              <CardTitle>Income ({incomeCategories.length})</CardTitle>
            </CardHeader>
            <div className="space-y-1">
              {incomeCategories.map((c) => <CategoryItem key={c.id} category={c} />)}
            </div>
          </Card>
          <Card>
            <CardHeader>
              <CardTitle>Expense ({expenseCategories.length})</CardTitle>
            </CardHeader>
            <div className="space-y-1">
              {expenseCategories.map((c) => <CategoryItem key={c.id} category={c} />)}
            </div>
          </Card>
        </div>
      )}

      <Modal open={modalOpen} onOpenChange={setModalOpen} title="Add Category">
        <form onSubmit={(e) => { e.preventDefault(); createMutation.mutate() }} className="space-y-4">
          <Input id="cat-name" label="Name" value={form.name} onChange={(e) => setForm((p) => ({ ...p, name: e.target.value }))} required />
          <Select
            id="cat-type"
            label="Type"
            value={form.category_type}
            onChange={(e) => setForm((p) => ({ ...p, category_type: e.target.value as CategoryType }))}
            options={[{ value: 'income', label: 'Income' }, { value: 'expense', label: 'Expense' }]}
          />
          <div>
            <div className="flex items-end gap-2">
              <div className="flex-1">
                <Input id="cat-icon" label="Icon (emoji)" value={form.icon} onChange={(e) => setForm((p) => ({ ...p, icon: e.target.value }))} placeholder="e.g. 🏠 🍔 💰" />
              </div>
              {suggestedEmoji && (
                <button
                  type="button"
                  className="mb-0.5 flex items-center gap-1 rounded-full border border-gray-200 bg-gray-50 px-3 py-1.5 text-sm hover:bg-gray-100 transition-colors"
                  onClick={() => setForm((p) => ({ ...p, icon: suggestedEmoji }))}
                  title="Use suggested emoji"
                >
                  <span className="text-lg">{suggestedEmoji}</span>
                  <span className="text-xs text-gray-500">Suggested</span>
                </button>
              )}
            </div>
          </div>
          <div className="flex gap-3 pt-4">
            <Button type="submit" loading={createMutation.isPending} className="flex-1">Create</Button>
            <Button type="button" variant="outline" onClick={() => setModalOpen(false)}>Cancel</Button>
          </div>
        </form>
      </Modal>
    </div>
  )
}
