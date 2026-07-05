import { cn } from '@/lib/cn.ts'
import { formatCurrency } from '@/lib/formatters.ts'

interface CurrencyDisplayProps {
  amount: string | number | null | undefined
  currency?: string
  className?: string
  colorize?: boolean // green for positive, red for negative
  size?: 'sm' | 'md' | 'lg'
}

const sizeStyles = {
  sm: 'text-sm',
  md: 'text-base',
  lg: 'text-2xl font-bold',
}

export function CurrencyDisplay({ amount, currency = 'INR', className, colorize = false, size = 'md' }: CurrencyDisplayProps) {
  const num = amount == null ? 0 : typeof amount === 'string' ? parseFloat(amount) || 0 : amount
  const colorClass = colorize
    ? num > 0 ? 'text-green-600' : num < 0 ? 'text-red-600' : 'text-gray-900'
    : ''

  return (
    <span className={cn(sizeStyles[size], colorClass, className)}>
      {formatCurrency(amount, currency)}
    </span>
  )
}
