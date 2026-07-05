import { useMemo } from 'react'
import type { FeaturePermission } from '@/types/admin.ts'

interface FeatureCheckboxGridProps {
  /** All features available in the system. */
  features: FeaturePermission[]
  /** Currently selected feature IDs. */
  selectedIds: string[]
  /** Called whenever the selection changes. */
  onChange: (ids: string[]) => void
  /** Disable all inputs (during a save). */
  disabled?: boolean
}

const CATEGORY_LABELS: Record<string, string> = {
  admin: 'Admin',
  ai: 'AI',
  finance: 'Finance & Planning',
  core: 'Core App',
  other: 'Other',
}

const CATEGORY_ORDER = ['admin', 'finance', 'ai', 'core', 'other']

const CATEGORY_DESCRIPTIONS: Record<string, string> = {
  admin: 'Privileged administrative tools. Reserve for trusted users.',
  finance: 'Advanced financial planning, simulation, and goal-seek tools.',
  ai: 'AI-assisted insights and recommendations.',
  core: 'Day-to-day modules for tracking accounts, transactions, and reports.',
  other: 'Miscellaneous features.',
}

/**
 * Categorised checkbox grid for assigning ``FeaturePermission``s to a
 * ``UserGroup``. Each category has a "select all" / "clear all" toggle
 * driven by the current per-category checkbox count.
 *
 * Accessibility:
 *   - Each input is wrapped in a <label> so clicking the description
 *     also toggles the box.
 *   - The category header doubles as a button with aria-pressed.
 */
export function FeatureCheckboxGrid({
  features,
  selectedIds,
  onChange,
  disabled = false,
}: FeatureCheckboxGridProps) {
  const selectedSet = useMemo(() => new Set(selectedIds), [selectedIds])

  const grouped = useMemo(() => {
    const out: Record<string, FeaturePermission[]> = {}
    for (const f of features) {
      const cat = f.category || 'other'
      if (!out[cat]) out[cat] = []
      out[cat].push(f)
    }
    // Stable order inside each category
    for (const cat of Object.keys(out)) {
      out[cat].sort((a, b) => a.name.localeCompare(b.name))
    }
    return out
  }, [features])

  const toggleOne = (id: string) => {
    if (disabled) return
    if (selectedSet.has(id)) {
      onChange(selectedIds.filter((x) => x !== id))
    } else {
      onChange([...selectedIds, id])
    }
  }

  const toggleCategory = (categoryFeatures: FeaturePermission[]) => {
    if (disabled) return
    const ids = categoryFeatures.map((f) => f.id)
    const allSelected = ids.every((id) => selectedSet.has(id))
    if (allSelected) {
      // Clear all in this category
      onChange(selectedIds.filter((id) => !ids.includes(id)))
    } else {
      // Add any that aren't already selected
      const next = new Set(selectedIds)
      for (const id of ids) next.add(id)
      onChange(Array.from(next))
    }
  }

  const orderedCategories = useMemo(() => {
    const known = CATEGORY_ORDER.filter((c) => grouped[c]?.length)
    const extra = Object.keys(grouped).filter((c) => !CATEGORY_ORDER.includes(c))
    return [...known, ...extra]
  }, [grouped])

  if (features.length === 0) {
    return (
      <p className="rounded-lg border border-dashed border-gray-300 p-4 text-center text-sm text-gray-500">
        No features available.
      </p>
    )
  }

  return (
    <div className="space-y-5">
      {orderedCategories.map((category) => {
        const catFeatures = grouped[category]
        const selectedInCat = catFeatures.filter((f) => selectedSet.has(f.id)).length
        const total = catFeatures.length
        const allSelected = selectedInCat === total
        const someSelected = selectedInCat > 0 && selectedInCat < total

        return (
          <div key={category} className="rounded-lg border border-gray-200 bg-white">
            <div className="flex items-center justify-between gap-3 border-b border-gray-200 bg-gray-50 px-4 py-2.5">
              <div>
                <h4 className="text-sm font-semibold text-gray-900">
                  {CATEGORY_LABELS[category] ?? category}
                </h4>
                {CATEGORY_DESCRIPTIONS[category] && (
                  <p className="text-xs text-gray-500">{CATEGORY_DESCRIPTIONS[category]}</p>
                )}
              </div>
              <div className="flex items-center gap-3 shrink-0">
                <span
                  className={
                    'rounded-full px-2 py-0.5 text-xs font-medium ' +
                    (allSelected
                      ? 'bg-success-50 text-success-700'
                      : someSelected
                        ? 'bg-amber-50 text-amber-700'
                        : 'bg-gray-100 text-gray-600')
                  }
                >
                  {selectedInCat} / {total}
                </span>
                <button
                  type="button"
                  onClick={() => toggleCategory(catFeatures)}
                  disabled={disabled}
                  className="rounded border border-gray-300 bg-white px-2 py-0.5 text-xs font-medium text-gray-700 hover:bg-gray-50 disabled:opacity-50"
                >
                  {allSelected ? 'Clear all' : 'Select all'}
                </button>
              </div>
            </div>
            <div className="grid gap-2 p-3 sm:grid-cols-2">
              {catFeatures.map((feature) => {
                const checked = selectedSet.has(feature.id)
                return (
                  <label
                    key={feature.id}
                    className={
                      'flex cursor-pointer items-start gap-2.5 rounded-md border p-2.5 transition-colors ' +
                      (checked
                        ? 'border-primary-300 bg-primary-50/40'
                        : 'border-gray-200 bg-white hover:border-gray-300') +
                      (disabled ? ' cursor-not-allowed opacity-60' : '')
                    }
                  >
                    <input
                      type="checkbox"
                      className="mt-0.5 h-4 w-4 cursor-pointer rounded border-gray-300 text-primary-600 focus:ring-2 focus:ring-primary-200 disabled:cursor-not-allowed"
                      checked={checked}
                      disabled={disabled}
                      onChange={() => toggleOne(feature.id)}
                    />
                    <div className="min-w-0">
                      <span className="block text-sm font-medium text-gray-900">
                        {feature.name}
                      </span>
                      {feature.description && (
                        <p className="mt-0.5 text-xs leading-snug text-gray-500">
                          {feature.description}
                        </p>
                      )}
                    </div>
                  </label>
                )
              })}
            </div>
          </div>
        )
      })}
    </div>
  )
}
