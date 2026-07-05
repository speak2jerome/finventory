import { useEffect, useMemo, useRef, useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import CodeMirror from '@uiw/react-codemirror'
import { sql, PostgreSQL } from '@codemirror/lang-sql'
import {
  AlertTriangle,
  CheckCircle2,
  ChevronLeft,
  ChevronRight,
  Database,
  History,
  KeyRound,
  Lock,
  Mail,
  Play,
  RefreshCw,
  ShieldAlert,
  Table as TableIcon,
  XCircle,
} from 'lucide-react'

import { Button } from '@/components/ui/Button.tsx'
import { Card, CardTitle } from '@/components/ui/Card.tsx'
import { OTPInput } from '@/components/auth/OTPInput.tsx'
import { useAuth } from '@/contexts/AuthContext.tsx'
import { adminApi } from '@/lib/api/endpoints/admin.ts'

type AccessStep = 'idle' | 'awaiting_otp' | 'unlocked'

interface QueryResult {
  columns: string[]
  rows: unknown[][]
  row_count: number
  page: number
  page_size: number
  duration_ms: number
  truncated: boolean
}

interface QueryHistoryEntry {
  id: string
  sql: string
  status: 'success' | 'error' | 'blocked'
  error: string
  row_count: number
  duration_ms: number
  truncated: boolean
  executed_at: string
}

const PAGE_SIZE = 100

function formatDateTime(iso: string): string {
  return new Date(iso).toLocaleString('en-IN', { hour12: false })
}

function formatCell(value: unknown): string {
  if (value === null || value === undefined) return '∅'
  if (typeof value === 'object') return JSON.stringify(value)
  return String(value)
}

export function AdminDBConsolePage() {
  const { user } = useAuth()
  const queryClient = useQueryClient()

  // ------------------------------- access gate
  const [step, setStep] = useState<AccessStep>('idle')
  const [otp, setOtp] = useState('')
  const [accessError, setAccessError] = useState('')
  const [accessMsg, setAccessMsg] = useState('')
  const [accessLoading, setAccessLoading] = useState(false)
  const [clientToken, setClientToken] = useState<string | null>(null)
  const clientTokenRef = useRef<string | null>(null) // for cleanup callbacks

  useEffect(() => {
    clientTokenRef.current = clientToken
  }, [clientToken])

  const requestAccess = async () => {
    setAccessError('')
    setAccessMsg('')
    setAccessLoading(true)
    try {
      const data = await adminApi.requestDBConsoleAccess()
      setStep('awaiting_otp')
      setAccessMsg(data.detail)
    } catch (err) {
      const e = err as { response?: { status?: number; data?: { detail?: string } } }
      if (e?.response?.status === 429) {
        setAccessError('Too many requests. Please wait a few minutes and try again.')
      } else {
        setAccessError(e?.response?.data?.detail || 'Could not send the verification code.')
      }
    } finally {
      setAccessLoading(false)
    }
  }

  const submitOTP = async (codeOverride?: string) => {
    const code = (codeOverride ?? otp).trim()
    if (code.length !== 6) {
      setAccessError('Please enter the 6-digit code from your email.')
      return
    }
    setAccessError('')
    setAccessLoading(true)
    try {
      const data = await adminApi.confirmDBConsoleAccess({ otp: code })
      setClientToken(data.client_token)
      setStep('unlocked')
      setAccessMsg('')
      setOtp('')
    } catch (err) {
      const e = err as { response?: { data?: { detail?: string } } }
      setAccessError(e?.response?.data?.detail || 'Could not verify the code.')
    } finally {
      setAccessLoading(false)
    }
  }

  // -------- Auto-revoke on tab close & component unmount (route change)
  useEffect(() => {
    const handler = () => {
      const tok = clientTokenRef.current
      if (!tok) return
      // sendBeacon survives the unload; fallback to fetch with keepalive.
      try {
        const blob = new Blob([], { type: 'application/json' })
        const url = '/api/v1/admin/db-console/revoke/'
        const headers = {
          'X-DB-Console-Token': tok,
          Authorization: `Bearer ${localStorage.getItem('access_token') || ''}`,
        }
        // sendBeacon doesn't accept headers, so we use fetch keepalive.
        fetch(url, {
          method: 'POST',
          keepalive: true,
          headers,
          body: blob,
        }).catch(() => {})
      } catch {
        // ignore — best effort
      }
    }
    window.addEventListener('pagehide', handler)
    return () => {
      window.removeEventListener('pagehide', handler)
      // Component unmounting (route change) — revoke now too.
      handler()
    }
  }, [])

  // ------------------------------- post-unlock data
  const { data: schemaData } = useQuery({
    queryKey: ['admin', 'db_console', 'schema', clientToken],
    queryFn: () => adminApi.getDBConsoleSchema(clientToken!),
    enabled: !!clientToken,
  })

  const { data: historyData, refetch: refetchHistory } = useQuery({
    queryKey: ['admin', 'db_console', 'history', clientToken],
    queryFn: () => adminApi.getDBConsoleHistory(clientToken!),
    enabled: !!clientToken,
  })

  // ------------------------------- query editor
  const [sqlText, setSqlText] = useState<string>('SELECT id, email, role, created_at\nFROM users\nORDER BY created_at DESC\nLIMIT 20;')
  const [page, setPage] = useState(1)
  const [result, setResult] = useState<QueryResult | null>(null)
  const [queryError, setQueryError] = useState('')

  // CodeMirror SQL dialect with autocomplete fed by the live schema.
  // PostgreSQL is the most ANSI-compatible dialect and works fine for
  // SQLite syntax in dev too.
  const sqlExtensions = useMemo(() => {
    const tableSchemas: Record<string, string[]> = schemaData?.tables ?? {}
    return [
      sql({
        dialect: PostgreSQL,
        schema: tableSchemas,
        upperCaseKeywords: true,
      }),
    ]
  }, [schemaData])

  const runMutation = useMutation({
    mutationFn: (params: { sql: string; page: number }) =>
      adminApi.runDBConsoleQuery(clientToken!, {
        sql: params.sql,
        page: params.page,
        page_size: PAGE_SIZE,
      }),
    onSuccess: (data) => {
      setResult(data as QueryResult)
      setQueryError('')
      void refetchHistory()
    },
    onError: (err: { response?: { status?: number; data?: { detail?: string; code?: string } } }) => {
      const status = err?.response?.status
      const detail = err?.response?.data?.detail || 'Query failed.'
      if (status === 401) {
        // Session is dead — kick the user back to the OTP gate.
        setClientToken(null)
        setStep('idle')
        setAccessError('Your DB console session expired. Please request a new code.')
        setResult(null)
      } else {
        setQueryError(detail)
      }
      void refetchHistory()
    },
  })

  const runQuery = (overridePage?: number) => {
    const usePage = overridePage ?? page
    setPage(usePage)
    runMutation.mutate({ sql: sqlText, page: usePage })
  }

  // ------------------------------- render
  if (step !== 'unlocked') {
    return (
      <div className="page-container max-w-2xl">
        <div className="page-header">
          <h1 className="page-title">Database console</h1>
          <p className="page-description">
            Read-only access to the live production database. SELECT queries only —
            never INSERT, UPDATE, or DDL.
          </p>
        </div>

        <Card className="border-amber-200 bg-amber-50/40">
          <div className="flex items-start gap-3">
            <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-lg bg-amber-100 text-amber-700">
              <Lock className="h-5 w-5" />
            </div>
            <div className="flex-1">
              <CardTitle className="mb-1">Verify your identity</CardTitle>
              <p className="text-sm text-gray-600">
                Access to the DB console is gated by a one-time code emailed to{' '}
                <strong className="text-gray-900">{user?.email}</strong>. Sessions are valid for{' '}
                2&nbsp;hours and revoke automatically when you close the tab or change the page.
              </p>
            </div>
          </div>

          {accessError && (
            <div className="mt-4 rounded-lg bg-danger-50 px-4 py-3 text-sm text-danger-700">
              {accessError}
            </div>
          )}
          {accessMsg && (
            <div className="mt-4 rounded-lg bg-primary-50 px-4 py-3 text-sm text-primary-700">
              {accessMsg}
            </div>
          )}

          {step === 'idle' && (
            <div className="mt-4">
              <Button onClick={requestAccess} loading={accessLoading}>
                <Mail className="mr-1.5 h-4 w-4" />
                Send verification code
              </Button>
            </div>
          )}

          {step === 'awaiting_otp' && (
            <div className="mt-5 space-y-4">
              <OTPInput
                value={otp}
                onChange={setOtp}
                onComplete={(code) => void submitOTP(code)}
                autoFocus
                disabled={accessLoading}
                error={!!accessError}
              />
              <div className="flex items-center justify-between">
                <button
                  type="button"
                  onClick={() => {
                    setStep('idle')
                    setOtp('')
                    setAccessError('')
                    setAccessMsg('')
                  }}
                  disabled={accessLoading}
                  className="text-sm text-gray-500 hover:text-gray-700"
                >
                  Back
                </button>
                <Button
                  onClick={() => void submitOTP()}
                  loading={accessLoading}
                  disabled={otp.length !== 6}
                >
                  <KeyRound className="mr-1.5 h-4 w-4" />
                  Unlock console
                </Button>
              </div>
            </div>
          )}
        </Card>

        <Card className="mt-4 border-danger-200 bg-danger-50/30">
          <div className="flex items-start gap-3">
            <ShieldAlert className="mt-0.5 h-5 w-5 shrink-0 text-danger-600" />
            <div className="text-xs text-danger-700">
              <p className="font-semibold">Security notice</p>
              <ul className="mt-1 ml-4 list-disc space-y-0.5">
                <li>All queries are logged with your account, the SQL text, and the result count.</li>
                <li>Anything other than a single SELECT is rejected before reaching the database.</li>
                <li>Sessions auto-revoke when you close the tab, change pages, or after 2 hours.</li>
                <li>Three wrong OTP codes locks you out for 30 minutes.</li>
              </ul>
            </div>
          </div>
        </Card>
      </div>
    )
  }

  // -------------------------- unlocked: full console UI
  const tables = schemaData?.tables ?? {}
  const tableNames = Object.keys(tables).sort()
  const history: QueryHistoryEntry[] = (historyData?.queries ?? []) as QueryHistoryEntry[]

  return (
    <div className="page-container max-w-7xl">
      <div className="page-header flex items-center justify-between gap-3">
        <div>
          <h1 className="page-title flex items-center gap-2">
            <Database className="h-6 w-6 text-primary-500" />
            Database console
          </h1>
          <p className="page-description">
            Read-only · session valid for 2 hours · {tableNames.length} table{tableNames.length !== 1 ? 's' : ''} discovered
          </p>
        </div>
        <Button
          variant="outline"
          size="sm"
          onClick={() => {
            if (clientToken) {
              void adminApi.revokeDBConsoleAccess(clientToken)
            }
            setClientToken(null)
            setStep('idle')
            setResult(null)
            queryClient.removeQueries({ queryKey: ['admin', 'db_console'] })
          }}
        >
          <Lock className="mr-1.5 h-4 w-4" />
          End session
        </Button>
      </div>

      <div className="grid gap-4 lg:grid-cols-[16rem_1fr]">
        {/* Schema sidebar */}
        <div className="space-y-3">
          <Card padding="sm" className="max-h-[24rem] overflow-y-auto">
            <h3 className="mb-2 flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-gray-500">
              <TableIcon className="h-3.5 w-3.5" /> Tables
            </h3>
            <ul className="space-y-1 text-xs">
              {tableNames.map((t) => (
                <li key={t}>
                  <button
                    type="button"
                    onClick={() => setSqlText(`SELECT * FROM ${t} LIMIT 100;`)}
                    className="block w-full truncate rounded px-2 py-1 text-left font-mono text-gray-700 hover:bg-primary-50 hover:text-primary-700"
                    title={`Columns: ${tables[t].join(', ')}`}
                  >
                    {t}
                    <span className="ml-1 text-gray-400">({tables[t].length})</span>
                  </button>
                </li>
              ))}
            </ul>
          </Card>

          <Card padding="sm" className="max-h-[24rem] overflow-y-auto">
            <h3 className="mb-2 flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-gray-500">
              <History className="h-3.5 w-3.5" /> Recent queries
            </h3>
            {history.length === 0 ? (
              <p className="text-xs text-gray-400">No queries yet.</p>
            ) : (
              <ul className="space-y-1.5 text-xs">
                {history.slice(0, 50).map((q) => (
                  <li key={q.id}>
                    <button
                      type="button"
                      onClick={() => setSqlText(q.sql)}
                      className="block w-full rounded px-2 py-1 text-left hover:bg-gray-50"
                      title={`${q.status} · ${q.row_count} rows · ${q.duration_ms} ms · ${formatDateTime(q.executed_at)}`}
                    >
                      <div className="flex items-center gap-1">
                        {q.status === 'success' && (
                          <CheckCircle2 className="h-3 w-3 shrink-0 text-success-500" />
                        )}
                        {q.status === 'error' && (
                          <XCircle className="h-3 w-3 shrink-0 text-danger-500" />
                        )}
                        {q.status === 'blocked' && (
                          <ShieldAlert className="h-3 w-3 shrink-0 text-amber-500" />
                        )}
                        <span className="truncate font-mono text-[11px] text-gray-700">
                          {q.sql.replace(/\s+/g, ' ').slice(0, 50)}
                        </span>
                      </div>
                      <div className="mt-0.5 ml-4 text-[10px] text-gray-400">
                        {formatDateTime(q.executed_at)}
                      </div>
                    </button>
                  </li>
                ))}
              </ul>
            )}
          </Card>
        </div>

        {/* Editor + results */}
        <div className="space-y-4">
          <Card padding="none" className="overflow-hidden">
            <div className="border-b border-gray-200 bg-gray-50 px-3 py-2 text-xs text-gray-500">
              SQL editor — only SELECT and WITH queries are accepted.
            </div>
            <CodeMirror
              value={sqlText}
              height="200px"
              extensions={sqlExtensions}
              onChange={setSqlText}
              basicSetup={{
                lineNumbers: true,
                highlightActiveLine: true,
                highlightActiveLineGutter: true,
                autocompletion: true,
                bracketMatching: true,
                closeBrackets: true,
              }}
            />
            <div className="flex items-center justify-between gap-2 border-t border-gray-200 bg-gray-50 px-3 py-2">
              <div className="text-xs text-gray-500">
                Results are limited to {PAGE_SIZE} rows per page.
              </div>
              <Button
                onClick={() => runQuery(1)}
                loading={runMutation.isPending}
                disabled={!sqlText.trim()}
              >
                <Play className="mr-1.5 h-4 w-4" />
                Run query
              </Button>
            </div>
          </Card>

          {queryError && (
            <Card className="border-danger-200 bg-danger-50/40">
              <div className="flex items-start gap-3">
                <AlertTriangle className="mt-0.5 h-5 w-5 shrink-0 text-danger-600" />
                <div className="flex-1">
                  <p className="text-sm font-semibold text-danger-900">Query rejected</p>
                  <p className="mt-0.5 text-sm text-danger-700">{queryError}</p>
                </div>
              </div>
            </Card>
          )}

          {result && (
            <Card padding="none">
              <div className="flex items-center justify-between border-b border-gray-200 bg-gray-50 px-4 py-2 text-xs text-gray-500">
                <div>
                  <strong className="text-gray-900">{result.row_count}</strong> row{result.row_count !== 1 ? 's' : ''}
                  {result.truncated && ' (page truncated to limit)'} · {result.duration_ms} ms · page {result.page}
                </div>
                <div className="flex items-center gap-1">
                  <button
                    type="button"
                    onClick={() => runQuery(Math.max(1, page - 1))}
                    disabled={page <= 1 || runMutation.isPending}
                    className="rounded border border-gray-300 px-2 py-0.5 text-xs disabled:opacity-40"
                  >
                    <ChevronLeft className="h-3.5 w-3.5" />
                  </button>
                  <button
                    type="button"
                    onClick={() => runQuery(page + 1)}
                    disabled={!result.truncated || runMutation.isPending}
                    className="rounded border border-gray-300 px-2 py-0.5 text-xs disabled:opacity-40"
                  >
                    <ChevronRight className="h-3.5 w-3.5" />
                  </button>
                  <button
                    type="button"
                    onClick={() => runQuery(page)}
                    className="rounded border border-gray-300 px-2 py-0.5 text-xs"
                    title="Re-run"
                  >
                    <RefreshCw className="h-3.5 w-3.5" />
                  </button>
                </div>
              </div>
              <div className="max-h-[60vh] overflow-auto">
                <table className="w-full text-xs">
                  <thead className="sticky top-0 bg-gray-100">
                    <tr>
                      {result.columns.map((col) => (
                        <th
                          key={col}
                          className="border-b border-gray-200 px-3 py-2 text-left font-semibold text-gray-700"
                        >
                          {col}
                        </th>
                      ))}
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-gray-100 font-mono">
                    {result.rows.map((row, ri) => (
                      <tr key={ri} className="hover:bg-primary-50/40">
                        {row.map((cell, ci) => (
                          <td key={ci} className="px-3 py-1.5 text-gray-700">
                            <span className="block max-w-xs truncate" title={formatCell(cell)}>
                              {formatCell(cell)}
                            </span>
                          </td>
                        ))}
                      </tr>
                    ))}
                    {result.rows.length === 0 && (
                      <tr>
                        <td colSpan={result.columns.length || 1} className="px-3 py-6 text-center text-gray-400">
                          No rows.
                        </td>
                      </tr>
                    )}
                  </tbody>
                </table>
              </div>
            </Card>
          )}
        </div>
      </div>
    </div>
  )
}
