import { useState } from 'react'
import { Plus, Search } from 'lucide-react'
import { Button } from '@/components/ui/Button.tsx'
import { Input } from '@/components/ui/Input.tsx'
import { Select } from '@/components/ui/Select.tsx'
import { Card } from '@/components/ui/Card.tsx'
import { SlideOver } from '@/components/ui/SlideOver.tsx'
import { StatusBadge } from '@/components/ui/StatusBadge.tsx'
import { Badge } from '@/components/ui/Badge.tsx'
import { DataTable, type Column } from '@/components/data/DataTable.tsx'
import { Pagination } from '@/components/data/Pagination.tsx'
import { CurrencyDisplay } from '@/components/data/CurrencyDisplay.tsx'
import { useTransactions } from '@/hooks/useTransactions.ts'
import { TransactionForm } from './TransactionForm.tsx'
import { formatDate } from '@/lib/formatters.ts'
import type { Transaction, TransactionType, TransactionFilters } from '@/types/transaction.ts'

const typeOptions = [
  { value: '', label: 'All types' },
  { value: 'income', label: 'Income' },
  { value: 'expense', label: 'Expense' },
  { value: 'transfer', label: 'Transfer' },
  { value: 'investment_buy', label: 'Investment Buy' },
  { value: 'investment_sell', label: 'Investment Sell' },
  { value: 'liability_payment', label: 'Liability Payment' },
]

const typeBadgeVariant: Record<string, 'success' | 'danger' | 'info' | 'warning' | 'default'> = {
  income: 'success',
  expense: 'danger',
  transfer: 'info',
  investment_buy: 'warning',
  investment_sell: 'info',
  liability_payment: 'danger',
  adjustment: 'default',
}

const columns: Column<Transaction>[] = [
  {
    key: 'date',
    header: 'Date',
    sortable: true,
    render: (t) => <span className="text-gray-500">{formatDate(t.date)}</span>,
    className: 'w-28',
  },
  {
    key: 'description',
    header: 'Description',
    sortable: true,
    render: (t) => (
      <div>
        <p className="font-medium text-gray-900">{t.description}</p>
        {t.category_name && <p className="text-xs text-gray-500">{t.category_name}</p>}
      </div>
    ),
  },
  {
    key: 'type',
    header: 'Type',
    render: (t) => (
      <Badge variant={typeBadgeVariant[t.transaction_type] ?? 'default'}>
        {t.transaction_type.replaceAll('_', ' ')}
      </Badge>
    ),
    className: 'w-32',
  },
  {
    key: 'account',
    header: 'Account',
    render: (t) => (
      <span>{t.account_name}{t.to_account_name ? ` → ${t.to_account_name}` : ''}</span>
    ),
  },
  {
    key: 'amount',
    header: 'Amount',
    sortable: true,
    render: (t) => {
      const isNeg = ['expense', 'investment_buy', 'liability_payment'].includes(t.transaction_type)
      return (
        <span className={isNeg ? 'text-red-600 font-medium' : 'text-green-600 font-medium'}>
          {isNeg ? '-' : '+'}
          <CurrencyDisplay amount={t.amount} size="sm" />
        </span>
      )
    },
    className: 'w-32 text-right',
  },
  {
    key: 'status',
    header: 'Status',
    render: (t) => <StatusBadge status={t.status} />,
    className: 'w-28',
  },
]

export function TransactionsPage() {
  const [filters, setFilters] = useState<TransactionFilters>({
    page: 1,
    page_size: 20,
    ordering: '-date',
  })
  const [search, setSearch] = useState('')
  const [slideOverOpen, setSlideOverOpen] = useState(false)
  const [editingTransaction, setEditingTransaction] = useState<Transaction | null>(null)

  const { data, isLoading } = useTransactions({
    ...filters,
    search: search || undefined,
  })

  const handleSort = (key: string, direction: 'asc' | 'desc') => {
    setFilters((prev) => ({
      ...prev,
      ordering: direction === 'desc' ? `-${key}` : key,
      page: 1,
    }))
  }

  const handleRowClick = (transaction: Transaction) => {
    setEditingTransaction(transaction)
    setSlideOverOpen(true)
  }

  const handleCreate = () => {
    setEditingTransaction(null)
    setSlideOverOpen(true)
  }

  const handleFormSuccess = () => {
    setSlideOverOpen(false)
    setEditingTransaction(null)
  }

  const totalPages = data ? Math.ceil(data.count / (filters.page_size ?? 20)) : 0

  // Parse sort from ordering string
  const sortKey = filters.ordering?.replace('-', '') ?? 'date'
  const sortDirection = filters.ordering?.startsWith('-') ? 'desc' as const : 'asc' as const

  return (
    <div className="page-container">
      <div className="page-header flex items-center justify-between">
        <div>
          <h1 className="page-title">Transactions</h1>
          <p className="page-description">View and manage all your transactions</p>
        </div>
        <Button onClick={handleCreate}>
          <Plus className="h-4 w-4" />
          Add Transaction
        </Button>
      </div>

      {/* Filters */}
      <Card padding="sm" className="mb-6">
        <div className="flex flex-wrap items-center gap-3">
          <div className="relative flex-1 min-w-[200px]">
            <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-gray-400" />
            <input
              type="text"
              placeholder="Search transactions..."
              value={search}
              onChange={(e) => { setSearch(e.target.value); setFilters((p) => ({ ...p, page: 1 })) }}
              className="w-full rounded-lg border border-gray-300 py-2 pl-9 pr-3 text-sm focus:border-primary-500 focus:outline-none focus:ring-1 focus:ring-primary-500"
            />
          </div>
          <Select
            options={typeOptions}
            value={filters.transaction_type ?? ''}
            onChange={(e) =>
              setFilters((prev) => ({
                ...prev,
                transaction_type: (e.target.value || undefined) as TransactionType | undefined,
                page: 1,
              }))
            }
            className="w-40"
          />
          <Input
            type="date"
            value={filters.date_from ?? ''}
            onChange={(e) => setFilters((prev) => ({ ...prev, date_from: e.target.value || undefined, page: 1 }))}
            className="w-36"
            placeholder="From"
          />
          <Input
            type="date"
            value={filters.date_to ?? ''}
            onChange={(e) => setFilters((prev) => ({ ...prev, date_to: e.target.value || undefined, page: 1 }))}
            className="w-36"
            placeholder="To"
          />
        </div>
      </Card>

      {/* Table */}
      <Card padding="none">
        <DataTable
          columns={columns}
          data={data?.results ?? []}
          keyExtractor={(t) => t.id}
          loading={isLoading}
          emptyTitle="No transactions found"
          emptyDescription="Create your first transaction to get started"
          onSort={handleSort}
          sortKey={sortKey}
          sortDirection={sortDirection}
          onRowClick={handleRowClick}
        />
        {data && data.count > 0 && (
          <Pagination
            currentPage={filters.page ?? 1}
            totalPages={totalPages}
            totalCount={data.count}
            pageSize={filters.page_size ?? 20}
            onPageChange={(page) => setFilters((prev) => ({ ...prev, page }))}
          />
        )}
      </Card>

      {/* Create/Edit Slide-over */}
      <SlideOver
        open={slideOverOpen}
        onOpenChange={setSlideOverOpen}
        title={editingTransaction ? 'Edit Transaction' : 'New Transaction'}
        description={editingTransaction ? 'Update transaction details' : 'Record a new financial transaction'}
      >
        <TransactionForm
          transaction={editingTransaction}
          onSuccess={handleFormSuccess}
          onCancel={() => setSlideOverOpen(false)}
        />
      </SlideOver>
    </div>
  )
}
