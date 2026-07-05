import { cn } from '@/lib/cn.ts'

interface ProgressBarProps {
  value: number
  max?: number
  className?: string
  color?: 'primary' | 'accent' | 'success' | 'warning' | 'danger'
  showLabel?: boolean
}

const colorStyles = {
  primary: 'bg-primary-500',
  accent: 'bg-accent-500',
  success: 'bg-success-500',
  warning: 'bg-warning-500',
  danger: 'bg-danger-500',
}

export function ProgressBar({ value, max = 100, className, color = 'primary', showLabel }: ProgressBarProps) {
  const percentage = Math.min(Math.round((value / max) * 100), 100)

  return (
    <div className={cn('space-y-1', className)}>
      {showLabel && (
        <div className="flex justify-between text-xs text-gray-500">
          <span>{percentage}%</span>
        </div>
      )}
      <div className="h-2 w-full overflow-hidden rounded-full bg-gray-200">
        <div
          className={cn('h-full rounded-full transition-all', colorStyles[color])}
          style={{ width: `${percentage}%` }}
        />
      </div>
    </div>
  )
}
