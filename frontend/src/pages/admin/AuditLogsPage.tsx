import { useState } from 'react'
import { Card } from '@/components/ui/Card.tsx'
import { Badge } from '@/components/ui/Badge.tsx'
import { DataTable, type Column } from '@/components/data/DataTable.tsx'
import { Pagination } from '@/components/data/Pagination.tsx'
import { useQuery } from '@tanstack/react-query'
import { queryKeys } from '@/lib/queryKeys.ts'
import { adminApi } from '@/lib/api/endpoints/admin.ts'
import { formatDateTime } from '@/lib/formatters.ts'
import type { AuditLog } from '@/types/admin.ts'

const actionColors: Record<string, 'success' | 'warning' | 'danger' | 'info' | 'default'> = {
  create: 'success',
  update: 'info',
  delete: 'danger',
  void: 'danger',
  approve: 'success',
  skip: 'warning',
}

const columns: Column<AuditLog>[] = [
  {
    key: 'timestamp',
    header: 'Timestamp',
    render: (log) => <span className="text-xs text-gray-500">{formatDateTime(log.created_at)}</span>,
    className: 'w-40',
  },
  {
    key: 'user',
    header: 'User',
    render: (log) => <span className="font-medium">{log.user_email ?? log.user}</span>,
  },
  {
    key: 'action',
    header: 'Action',
    render: (log) => <Badge variant={actionColors[log.action] ?? 'default'}>{log.action}</Badge>,
  },
  {
    key: 'entity',
    header: 'Entity',
    render: (log) => (
      <span className="text-sm">
        {log.entity_type} <span className="text-gray-400">#{log.entity_id.slice(0, 8)}</span>
      </span>
    ),
  },
  {
    key: 'changes',
    header: 'Changes',
    render: (log) => (
      <span className="text-xs text-gray-500 truncate max-w-[200px] block">
        {Object.keys(log.changes).length > 0 ? JSON.stringify(log.changes).slice(0, 80) : '-'}
      </span>
    ),
  },
]

export function AuditLogsPage() {
  const [page, setPage] = useState(1)

  const { data, isLoading } = useQuery({
    queryKey: queryKeys.audit.list({ page }),
    queryFn: () => adminApi.listAuditLogs({ page, page_size: 25 }),
  })

  const totalPages = data ? Math.ceil(data.count / 25) : 0

  return (
    <div className="page-container">
      <div className="page-header">
        <h1 className="page-title">Audit Logs</h1>
        <p className="page-description">System-wide activity log</p>
      </div>

      <Card padding="none">
        <DataTable
          columns={columns}
          data={data?.results ?? []}
          keyExtractor={(log) => log.id}
          loading={isLoading}
          emptyTitle="No audit logs"
        />
        {data && data.count > 0 && (
          <Pagination currentPage={page} totalPages={totalPages} totalCount={data.count} pageSize={25} onPageChange={setPage} />
        )}
      </Card>
    </div>
  )
}
