import { useState, useMemo } from 'react'
import { ChevronLeft, ChevronRight, ArrowUpRight, ArrowDownRight, Calendar, TrendingUp, RefreshCw, Landmark } from 'lucide-react'
import {
  format,
  startOfMonth,
  endOfMonth,
  eachDayOfInterval,
  getDay,
  isSameDay,
  isToday,
  addMonths,
  subMonths,
} from 'date-fns'
import { useQuery } from '@tanstack/react-query'
import { queryKeys } from '@/lib/queryKeys.ts'
import { reportsApi } from '@/lib/api/endpoints/reports.ts'
import { Button } from '@/components/ui/Button.tsx'
import { Card, CardHeader, CardTitle } from '@/components/ui/Card.tsx'
import { Badge } from '@/components/ui/Badge.tsx'
import { Skeleton } from '@/components/ui/Skeleton.tsx'
import { formatCurrency } from '@/lib/formatters.ts'

interface CalendarEvent {
  id: string
  date: string
  name: string
  amount: number
  type: 'income' | 'expense' | 'investment' | 'emi_payment' | 'recurring'
  source: string
  category?: string
}

const EVENT_TYPE_CONFIG: Record<string, { color: string; dotColor: string; bgColor: string; textColor: string; icon: typeof ArrowUpRight; label: string }> = {
  income: { color: '#22c55e', dotColor: 'bg-green-500', bgColor: 'bg-green-50', textColor: 'text-green-700', icon: ArrowUpRight, label: 'Income' },
  expense: { color: '#ef4444', dotColor: 'bg-red-500', bgColor: 'bg-red-50', textColor: 'text-red-700', icon: ArrowDownRight, label: 'Expense' },
  investment: { color: '#8b5cf6', dotColor: 'bg-purple-500', bgColor: 'bg-purple-50', textColor: 'text-purple-700', icon: TrendingUp, label: 'Investment' },
  emi_payment: { color: '#f59e0b', dotColor: 'bg-orange-500', bgColor: 'bg-orange-50', textColor: 'text-orange-700', icon: Landmark, label: 'EMI Payment' },
  recurring: { color: '#3b82f6', dotColor: 'bg-blue-500', bgColor: 'bg-blue-50', textColor: 'text-blue-700', icon: RefreshCw, label: 'Recurring' },
}

const WEEKDAYS = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat']

function DayCell({
  date,
  events,
  isCurrentMonth,
  isSelected,
  onClick,
}: {
  date: Date
  events: CalendarEvent[]
  isCurrentMonth: boolean
  isSelected: boolean
  onClick: () => void
}) {
  const today = isToday(date)

  // Collect unique event types for this day
  const typeCounts = useMemo(() => {
    const counts: Record<string, number> = {}
    events.forEach((ev) => {
      counts[ev.type] = (counts[ev.type] || 0) + 1
    })
    return counts
  }, [events])

  const typeKeys = Object.keys(typeCounts)

  return (
    <button
      onClick={onClick}
      className={`
        flex min-h-[80px] flex-col rounded-lg border p-1.5 text-left transition-colors
        ${isCurrentMonth ? 'bg-white' : 'bg-gray-50 text-gray-400'}
        ${isSelected ? 'border-primary-500 ring-1 ring-primary-500' : 'border-gray-200 hover:border-gray-300'}
      `}
    >
      <span
        className={`
        inline-flex h-6 w-6 items-center justify-center rounded-full text-xs font-medium
        ${today ? 'bg-primary-500 text-white' : ''}
      `}
      >
        {date.getDate()}
      </span>
      {events.length > 0 && (
        <div className="mt-auto flex items-center gap-1 pt-1">
          {typeKeys.slice(0, 4).map((type) => (
            <span
              key={type}
              className={`h-2 w-2 rounded-full ${EVENT_TYPE_CONFIG[type]?.dotColor ?? 'bg-gray-400'}`}
              title={`${EVENT_TYPE_CONFIG[type]?.label}: ${typeCounts[type]}`}
            />
          ))}
          {events.length > 1 && (
            <span className="ml-auto text-[10px] font-medium text-gray-500">{events.length}</span>
          )}
        </div>
      )}
    </button>
  )
}

export function CalendarPage() {
  const [currentMonth, setCurrentMonth] = useState(new Date())
  const [selectedDate, setSelectedDate] = useState<Date | null>(null)

  const monthStart = startOfMonth(currentMonth)
  const monthEnd = endOfMonth(currentMonth)
  const days = eachDayOfInterval({ start: monthStart, end: monthEnd })

  // Pad start of month
  const startPadding = getDay(monthStart)
  const prevMonthEnd = endOfMonth(subMonths(currentMonth, 1))
  const paddingDays = Array.from({ length: startPadding }, (_, i) => {
    const d = new Date(prevMonthEnd)
    d.setDate(d.getDate() - startPadding + i + 1)
    return d
  })

  const allDays = [...paddingDays, ...days]
  // Pad end to complete the grid (multiple of 7)
  const remaining = 7 - (allDays.length % 7)
  if (remaining < 7) {
    for (let i = 1; i <= remaining; i++) {
      const d = new Date(monthEnd)
      d.setDate(d.getDate() + i)
      allDays.push(d)
    }
  }

  // Calculate date range for API call (including padding days)
  const visibleStart = format(allDays[0], 'yyyy-MM-dd')
  const visibleEnd = format(allDays[allDays.length - 1], 'yyyy-MM-dd')

  const { data: calendarData, isLoading } = useQuery<{ events: CalendarEvent[]; summary: { total_income: number; total_expenses: number; net: number } }>({
    queryKey: queryKeys.reports.calendarEvents({ start_date: visibleStart, end_date: visibleEnd }),
    queryFn: () => reportsApi.calendarEvents({ start_date: visibleStart, end_date: visibleEnd }),
  })
  const events = calendarData?.events

  const eventsByDate = useMemo(() => {
    const map = new Map<string, CalendarEvent[]>()
    if (!events) return map
    events.forEach((ev) => {
      const key = ev.date
      if (!map.has(key)) map.set(key, [])
      map.get(key)!.push(ev)
    })
    return map
  }, [events])

  // Month summary: income, expenses, net (only for current month's days)
  const monthSummary = useMemo(() => {
    let totalIncome = 0
    let totalExpenses = 0
    if (!events) return { totalIncome, totalExpenses, net: 0 }
    events.forEach((ev) => {
      // Only count events within the displayed month
      if (ev.date >= format(monthStart, 'yyyy-MM-dd') && ev.date <= format(monthEnd, 'yyyy-MM-dd')) {
        if (ev.type === 'income') {
          totalIncome += ev.amount
        } else {
          totalExpenses += ev.amount
        }
      }
    })
    return { totalIncome, totalExpenses, net: totalIncome - totalExpenses }
  }, [events, monthStart, monthEnd])

  const selectedDateStr = selectedDate ? format(selectedDate, 'yyyy-MM-dd') : null
  const selectedEvents = selectedDateStr ? eventsByDate.get(selectedDateStr) ?? [] : []

  return (
    <div className="page-container">
      <div className="page-header">
        <h1 className="page-title">Calendar</h1>
        <p className="page-description">View your financial events on a timeline</p>
      </div>

      {/* Month Summary Bar */}
      <div className="mb-6 grid grid-cols-3 gap-4">
        <Card>
          <div className="p-4 text-center">
            <p className="text-xs font-medium text-gray-500">Total Income</p>
            <p className="mt-1 text-lg font-bold text-green-600">
              {isLoading ? '...' : formatCurrency(monthSummary.totalIncome)}
            </p>
          </div>
        </Card>
        <Card>
          <div className="p-4 text-center">
            <p className="text-xs font-medium text-gray-500">Total Expenses</p>
            <p className="mt-1 text-lg font-bold text-red-600">
              {isLoading ? '...' : formatCurrency(monthSummary.totalExpenses)}
            </p>
          </div>
        </Card>
        <Card>
          <div className="p-4 text-center">
            <p className="text-xs font-medium text-gray-500">Net</p>
            <p className={`mt-1 text-lg font-bold ${monthSummary.net >= 0 ? 'text-green-600' : 'text-red-600'}`}>
              {isLoading ? '...' : formatCurrency(monthSummary.net)}
            </p>
          </div>
        </Card>
      </div>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-4">
        <div className="lg:col-span-3">
          <Card>
            <CardHeader>
              <div className="flex items-center gap-3">
                <Button variant="ghost" size="sm" onClick={() => setCurrentMonth((m) => subMonths(m, 1))}>
                  <ChevronLeft className="h-4 w-4" />
                </Button>
                <h2 className="text-lg font-semibold text-gray-900">{format(currentMonth, 'MMMM yyyy')}</h2>
                <Button variant="ghost" size="sm" onClick={() => setCurrentMonth((m) => addMonths(m, 1))}>
                  <ChevronRight className="h-4 w-4" />
                </Button>
              </div>
              <Button variant="outline" size="sm" onClick={() => setCurrentMonth(new Date())}>
                Today
              </Button>
            </CardHeader>

            {/* Color legend */}
            <div className="flex flex-wrap items-center gap-4 border-b border-gray-100 px-4 pb-3">
              {Object.entries(EVENT_TYPE_CONFIG).map(([key, cfg]) => (
                <div key={key} className="flex items-center gap-1.5">
                  <span className={`h-2.5 w-2.5 rounded-full ${cfg.dotColor}`} />
                  <span className="text-xs text-gray-600">{cfg.label}</span>
                </div>
              ))}
            </div>

            {isLoading ? (
              <Skeleton className="m-4 h-[450px] rounded-lg" />
            ) : (
              <div className="grid grid-cols-7 gap-px p-2">
                {WEEKDAYS.map((d) => (
                  <div key={d} className="py-2 text-center text-xs font-semibold text-gray-500">
                    {d}
                  </div>
                ))}
                {allDays.map((date, i) => {
                  const dateStr = format(date, 'yyyy-MM-dd')
                  const dayEvents = eventsByDate.get(dateStr) ?? []
                  const isCurrentMonth = date.getMonth() === currentMonth.getMonth()
                  return (
                    <DayCell
                      key={i}
                      date={date}
                      events={dayEvents}
                      isCurrentMonth={isCurrentMonth}
                      isSelected={!!selectedDate && isSameDay(date, selectedDate)}
                      onClick={() => setSelectedDate(date)}
                    />
                  )
                })}
              </div>
            )}
          </Card>
        </div>

        {/* Day Detail Side Panel */}
        <div>
          <Card>
            <CardHeader>
              <CardTitle>{selectedDate ? format(selectedDate, 'MMM d, yyyy') : 'Select a date'}</CardTitle>
              {selectedEvents.length > 0 && (
                <span className="text-xs text-gray-500">{selectedEvents.length} event{selectedEvents.length !== 1 ? 's' : ''}</span>
              )}
            </CardHeader>
            {!selectedDate ? (
              <div className="flex flex-col items-center py-10 text-center">
                <Calendar className="mb-3 h-10 w-10 text-gray-300" />
                <p className="text-sm text-gray-500">Click on a date to see event details</p>
              </div>
            ) : selectedEvents.length === 0 ? (
              <div className="flex flex-col items-center py-10 text-center">
                <Calendar className="mb-3 h-10 w-10 text-gray-300" />
                <p className="text-sm text-gray-500">No events on this date</p>
              </div>
            ) : (
              <div className="space-y-2 p-1">
                {selectedEvents.map((ev) => {
                  const cfg = EVENT_TYPE_CONFIG[ev.type] ?? EVENT_TYPE_CONFIG.expense
                  const Icon = cfg.icon
                  const isIncome = ev.type === 'income'
                  return (
                    <div key={ev.id} className="rounded-lg border border-gray-100 p-3">
                      <div className="flex items-start gap-2.5">
                        <div className={`mt-0.5 flex h-7 w-7 shrink-0 items-center justify-center rounded-full ${cfg.bgColor}`}>
                          <Icon className={`h-3.5 w-3.5 ${cfg.textColor}`} />
                        </div>
                        <div className="min-w-0 flex-1">
                          <p className="truncate text-sm font-medium text-gray-900">{ev.name}</p>
                          <div className="mt-1 flex items-center gap-2">
                            <Badge className={`${cfg.bgColor} ${cfg.textColor} border-0 text-[10px]`}>
                              {cfg.label}
                            </Badge>
                            {ev.category && (
                              <span className="text-[10px] text-gray-400">{ev.category}</span>
                            )}
                          </div>
                        </div>
                        <div className="text-right">
                          <p className={`text-sm font-semibold ${isIncome ? 'text-green-600' : 'text-red-600'}`}>
                            {isIncome ? '+' : '-'}{formatCurrency(ev.amount)}
                          </p>
                        </div>
                      </div>
                    </div>
                  )
                })}
              </div>
            )}
          </Card>
        </div>
      </div>
    </div>
  )
}
