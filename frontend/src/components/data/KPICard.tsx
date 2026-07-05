import { cn } from '@/lib/cn.ts'
import type { LucideIcon } from 'lucide-react'

interface KPICardProps {
  title: string
  value: string
  change?: { value: string; isPositive: boolean }
  icon: LucideIcon
  iconColor?: string
  iconBg?: string
  className?: string
}

export function KPICard({ title, value, change, icon: Icon, iconColor = 'text-primary-600', iconBg = 'bg-primary-50', className }: KPICardProps) {
  return (
    <div className={cn('rounded-xl border border-gray-200 bg-white p-6 shadow-sm', className)}>
      <div className="flex items-start justify-between">
        <div>
          <p className="text-sm font-medium text-gray-500">{title}</p>
          <p className="mt-2 text-2xl font-bold text-gray-900">{value}</p>
          {change && (
            <p className={cn('mt-1 text-xs font-medium', change.isPositive ? 'text-green-600' : 'text-red-600')}>
              {change.isPositive ? '+' : ''}{change.value}
            </p>
          )}
        </div>
        <div className={cn('rounded-lg p-2.5', iconBg)}>
          <Icon className={cn('h-5 w-5', iconColor)} />
        </div>
      </div>
    </div>
  )
}
