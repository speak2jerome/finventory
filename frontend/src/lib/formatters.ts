/**
 * Parse a value as a finite number. Returns `fallback` (default 0) for any
 * non-numeric input, null, undefined, empty string, or NaN. Prevents NaN
 * propagation into financial calculations and currency formatting.
 */
export function safeParseFloat(value: unknown, fallback: number = 0): number {
  if (typeof value === 'number') return Number.isFinite(value) ? value : fallback
  if (value == null || value === '') return fallback
  const num = parseFloat(String(value))
  return Number.isFinite(num) ? num : fallback
}

/**
 * Parse a value as a finite integer. Returns `fallback` (default 0) for any
 * non-numeric input, null, undefined, empty string, or NaN.
 */
export function safeParseInt(value: unknown, fallback: number = 0): number {
  if (typeof value === 'number') return Number.isFinite(value) ? Math.trunc(value) : fallback
  if (value == null || value === '') return fallback
  const num = parseInt(String(value), 10)
  return Number.isFinite(num) ? num : fallback
}

export function formatCurrency(amount: string | number | null | undefined, currency = 'INR'): string {
  if (amount == null || amount === '') return '₹0'
  const num = typeof amount === 'string' ? parseFloat(amount) : amount
  if (isNaN(num)) return '₹0'
  return new Intl.NumberFormat('en-IN', {
    style: 'currency',
    currency,
    minimumFractionDigits: 0,
    maximumFractionDigits: 2,
  }).format(num)
}

export function formatDate(date: string | null | undefined): string {
  if (!date) return '—'
  const parsed = new Date(date)
  if (isNaN(parsed.getTime())) return '—'
  return parsed.toLocaleDateString('en-IN', {
    year: 'numeric',
    month: 'short',
    day: 'numeric',
  })
}

export function formatDateTime(date: string | null | undefined): string {
  if (!date) return '—'
  const parsed = new Date(date)
  if (isNaN(parsed.getTime())) return '—'
  return parsed.toLocaleDateString('en-IN', {
    year: 'numeric',
    month: 'short',
    day: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
  })
}

export function formatPercentage(value: number | string | null | undefined): string {
  if (value == null || value === '') return '0.00%'
  const num = typeof value === 'string' ? parseFloat(value) : value
  if (isNaN(num)) return '0.00%'
  return `${num.toFixed(2)}%`
}

export function formatCompactNumber(value: number | null | undefined): string {
  if (value == null || isNaN(value)) return '0'
  return new Intl.NumberFormat('en-IN', {
    notation: 'compact',
    maximumFractionDigits: 1,
  }).format(value)
}
