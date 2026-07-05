import { useState } from 'react'
import { Target } from 'lucide-react'
import { Card, CardHeader, CardTitle } from '@/components/ui/Card.tsx'
import { Button } from '@/components/ui/Button.tsx'
import { Input } from '@/components/ui/Input.tsx'
import { Select } from '@/components/ui/Select.tsx'
import { Badge } from '@/components/ui/Badge.tsx'
import { Modal } from '@/components/ui/Modal.tsx'
import { useInvestmentGoalSeekScenarios, useInvestmentGoalSeek } from '@/hooks/useInvestments.ts'
import { useLiabilityGoalSeekScenarios, useLiabilityGoalSeek } from '@/hooks/useLiabilities.ts'
import { useCreateGoalFromSeek } from '@/hooks/useGoals.ts'
import { useAccounts } from '@/hooks/useAccounts.ts'
import type { GoalSeekScenario, GoalSeekResult } from '@/types/goalSeek.ts'

interface GoalSeekSectionProps {
  instrumentType: 'investment' | 'liability'
  instrumentSubType: string
  instrumentId: string
  instrumentName: string
  bare?: boolean
}

export function GoalSeekSection({ instrumentType, instrumentId, instrumentName, bare = false }: GoalSeekSectionProps) {
  const scenariosQuery = instrumentType === 'investment'
    ? useInvestmentGoalSeekScenarios(instrumentId)
    : useLiabilityGoalSeekScenarios(instrumentId)

  const seekMutation = instrumentType === 'investment'
    ? useInvestmentGoalSeek()
    : useLiabilityGoalSeek()

  const [selectedScenario, setSelectedScenario] = useState('')
  const [params, setParams] = useState<Record<string, string>>({})
  const [result, setResult] = useState<GoalSeekResult | null>(null)
  const [createDialogOpen, setCreateDialogOpen] = useState(false)

  const scenarios: GoalSeekScenario[] = scenariosQuery.data ?? []
  const currentScenario = scenarios.find(s => s.key === selectedScenario)

  if (scenarios.length === 0) return null

  const handleScenarioChange = (key: string) => {
    setSelectedScenario(key)
    setParams({})
    setResult(null)
  }

  const handleParamChange = (name: string, value: string) => {
    setParams(prev => ({ ...prev, [name]: value }))
  }

  const handleCalculate = () => {
    if (!selectedScenario) return
    const convertedParams: Record<string, unknown> = {}
    for (const [k, v] of Object.entries(params)) {
      convertedParams[k] = v
    }
    seekMutation.mutate(
      { id: instrumentId, data: { scenario: selectedScenario, params: convertedParams } },
      { onSuccess: (data) => setResult(data as GoalSeekResult) }
    )
  }

  const scenarioOptions = [
    { value: '', label: 'Select a scenario...' },
    ...scenarios.map(s => ({ value: s.key, label: s.label })),
  ]

  const content = (
        <div className="space-y-4">
          <Select
            id="goal-seek-scenario"
            label="What-If Scenario"
            value={selectedScenario}
            onChange={(e) => handleScenarioChange(e.target.value)}
            options={scenarioOptions}
          />

          {currentScenario && (
            <>
              <p className="text-sm text-gray-500">{currentScenario.description}</p>

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                {currentScenario.inputs.map((input) => {
                  if (input.type === 'select' && input.options) {
                    return (
                      <Select
                        key={input.name}
                        id={`gs-${input.name}`}
                        label={input.label}
                        value={params[input.name] ?? ''}
                        onChange={(e) => handleParamChange(input.name, e.target.value)}
                        options={[{ value: '', label: 'Select...' }, ...input.options]}
                      />
                    )
                  }
                  return (
                    <Input
                      key={input.name}
                      id={`gs-${input.name}`}
                      label={input.label}
                      type={input.type === 'date' ? 'date' : 'number'}
                      step={input.type === 'decimal' || input.type === 'percentage' ? '0.01' : '1'}
                      min={input.min}
                      max={input.max}
                      value={params[input.name] ?? (input.default != null ? String(input.default) : '')}
                      onChange={(e) => handleParamChange(input.name, e.target.value)}
                    />
                  )
                })}
              </div>

              <Button onClick={handleCalculate} loading={seekMutation.isPending}>
                Calculate
              </Button>
            </>
          )}

          {result && (
            <div className="mt-4 space-y-4">
              <h4 className="text-sm font-semibold text-gray-700 border-b border-gray-200 pb-2">Results</h4>
              <div className="grid grid-cols-2 sm:grid-cols-3 gap-4">
                {Object.entries(result.results).map(([key, value]) => {
                  if (key === 'error' || key === 'message' || key === 'strategy') return null
                  const label = currentScenario?.result_labels?.[key] || key.replace(/_/g, ' ').replace(/\b\w/g, c => c.toUpperCase())
                  const isMonetary = key.includes('amount') || key.includes('emi') || key.includes('interest') || key.includes('payment') || key.includes('corpus') || key.includes('invested') || key.includes('gain') || key.includes('balance') || key.includes('rental') || key.includes('value') || key.includes('deposit') || key.includes('sip')
                  const isPct = key.includes('pct') || key.includes('rate')
                  const isSaved = key.includes('saved')

                  let displayValue = String(value)
                  if (typeof value === 'number') {
                    if (isMonetary) displayValue = `\u20B9${value.toLocaleString('en-IN', { maximumFractionDigits: 0 })}`
                    else if (isPct) displayValue = `${value}%`
                    else displayValue = value.toLocaleString('en-IN')
                  }

                  return (
                    <div key={key} className="rounded-lg border border-gray-200 p-3">
                      <p className="text-xs text-gray-500">{label}</p>
                      <p className={`text-lg font-semibold ${isSaved ? 'text-green-600' : 'text-gray-900'}`}>
                        {displayValue}
                      </p>
                    </div>
                  )
                })}
              </div>

              {result.can_create_goal && result.suggested_recurring && (
                <Button variant="outline" onClick={() => setCreateDialogOpen(true)}>
                  Create Goal & Schedule Payments
                </Button>
              )}
            </div>
          )}
        </div>
  )

  if (bare) {
    return (
      <>
        {content}
        {createDialogOpen && result && (
          <CreateGoalFromSeekDialog
            open={createDialogOpen}
            onOpenChange={setCreateDialogOpen}
            instrumentType={instrumentType}
            instrumentId={instrumentId}
            instrumentName={instrumentName}
            scenario={selectedScenario}
            suggestedGoal={result.suggested_goal}
            suggestedRecurring={result.suggested_recurring}
          />
        )}
      </>
    )
  }

  return (
    <>
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <Target className="h-5 w-5 text-primary-600" />
            Goal Seek Calculator
          </CardTitle>
        </CardHeader>
        <div className="px-6 pb-6">
          {content}
        </div>
      </Card>

      {createDialogOpen && result && (
        <CreateGoalFromSeekDialog
          open={createDialogOpen}
          onOpenChange={setCreateDialogOpen}
          instrumentType={instrumentType}
          instrumentId={instrumentId}
          instrumentName={instrumentName}
          scenario={selectedScenario}
          suggestedGoal={result.suggested_goal}
          suggestedRecurring={result.suggested_recurring}
        />
      )}
    </>
  )
}

function CreateGoalFromSeekDialog({
  open,
  onOpenChange,
  instrumentType,
  instrumentId,
  instrumentName,
  scenario,
  suggestedGoal,
  suggestedRecurring,
}: {
  open: boolean
  onOpenChange: (open: boolean) => void
  instrumentType: 'investment' | 'liability'
  instrumentId: string
  instrumentName: string
  scenario: string
  suggestedGoal?: { name: string; goal_type: string }
  suggestedRecurring?: { amount: string; frequency: string }
}) {
  const createMutation = useCreateGoalFromSeek()
  const { data: accountsData } = useAccounts({ page_size: 100 })
  const accounts = accountsData?.results ?? []

  const [goalName, setGoalName] = useState(suggestedGoal?.name || `Goal: ${instrumentName}`)
  const [createRecurring, setCreateRecurring] = useState(!!suggestedRecurring)
  const [recurringAmount, setRecurringAmount] = useState(suggestedRecurring?.amount || '')
  const [recurringAccount, setRecurringAccount] = useState('')

  const handleConfirm = () => {
    createMutation.mutate(
      {
        instrument_type: instrumentType,
        instrument_id: instrumentId,
        scenario,
        goal_name: goalName,
        goal_type: suggestedGoal?.goal_type || 'custom',
        create_recurring: createRecurring,
        recurring_amount: createRecurring ? recurringAmount : undefined,
        recurring_frequency: 'monthly',
        recurring_account: recurringAccount || undefined,
      },
      { onSuccess: () => onOpenChange(false) }
    )
  }

  return (
    <Modal open={open} onOpenChange={onOpenChange} title="Create Goal from Analysis" description={instrumentName}>
      <div className="space-y-4">
        <Input
          id="goal-name"
          label="Goal Name"
          value={goalName}
          onChange={(e) => setGoalName(e.target.value)}
        />

        <div className="rounded-lg border border-blue-200 bg-blue-50 p-3 text-sm text-blue-700">
          This goal was created from a goal-seek analysis on <strong>{instrumentName}</strong>.
        </div>

        <label className="flex items-center gap-2 text-sm">
          <input
            type="checkbox"
            checked={createRecurring}
            onChange={(e) => setCreateRecurring(e.target.checked)}
            className="h-4 w-4 rounded border-gray-300 text-primary-600"
          />
          Also create a recurring payment rule
        </label>

        {createRecurring && (
          <div className="space-y-3 pl-6 border-l-2 border-primary-200">
            <Input
              id="recurring-amount"
              label="Monthly Amount (\u20B9)"
              type="number"
              step="0.01"
              value={recurringAmount}
              onChange={(e) => setRecurringAmount(e.target.value)}
            />
            <Select
              id="recurring-account"
              label="Account"
              value={recurringAccount}
              onChange={(e) => setRecurringAccount(e.target.value)}
              options={accounts.map((a: any) => ({ value: a.id, label: a.name }))}
              placeholder="Select account"
            />
            <Badge variant="info">Source: Goal Seek</Badge>
          </div>
        )}
      </div>

      <div className="mt-6 flex justify-between">
        <Button variant="outline" onClick={() => onOpenChange(false)}>Cancel</Button>
        <Button onClick={handleConfirm} loading={createMutation.isPending} disabled={!goalName}>
          Create Goal{createRecurring ? ' & Recurring Rule' : ''}
        </Button>
      </div>
    </Modal>
  )
}
