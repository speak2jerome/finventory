import { useState, useEffect, useMemo } from 'react'
import { Modal } from '@/components/ui/Modal.tsx'
import { Button } from '@/components/ui/Button.tsx'
import { Input } from '@/components/ui/Input.tsx'
import { useForeclosureCharges } from '@/hooks/useLiabilities.ts'
import type { ForeclosureCharges } from '@/types/liability.ts'

interface ClosureReason {
  value: string
  label: string
}

interface LinkedRule {
  id: string
  name: string
  amount: string
  frequency: string
}

interface CloseInstrumentDialogProps {
  open: boolean
  onOpenChange: (open: boolean) => void
  instrumentName: string
  instrumentType: 'investment' | 'liability'
  instrumentId?: string
  closureReasons: ClosureReason[]
  linkedRules: LinkedRule[]
  onConfirm: (data: {
    closure_reason: string
    closure_notes: string
    settlement_amount?: string
    cancel_recurring: boolean
    foreclosure_charges?: ForeclosureCharges
  }) => void
  isPending: boolean
}

export function CloseInstrumentDialog({
  open,
  onOpenChange,
  instrumentName,
  instrumentType,
  instrumentId,
  closureReasons,
  linkedRules,
  onConfirm,
  isPending,
}: CloseInstrumentDialogProps) {
  const [step, setStep] = useState(1)
  const [closureReason, setClosureReason] = useState('')
  const [closureNotes, setClosureNotes] = useState('')
  const [cancelRecurring, setCancelRecurring] = useState(true)
  const [settlementAmount, setSettlementAmount] = useState('')

  // Foreclosure charges state
  const [fcPrincipal, setFcPrincipal] = useState(0)
  const [fcAccruedInterest, setFcAccruedInterest] = useState(0)
  const [fcPenaltyPct, setFcPenaltyPct] = useState(0)
  const [fcProcessingFee, setFcProcessingFee] = useState(0)
  const [fcCustomCharges, setFcCustomCharges] = useState<{ name: string; amount: number }[]>([])

  const isForeclosure = closureReason === 'foreclosure' && instrumentType === 'liability'
  const hasLinkedRules = linkedRules.length > 0

  const foreclosureQuery = useForeclosureCharges(
    instrumentId || '',
    isForeclosure,
  )

  // Pre-fill foreclosure charges when data loads
  useEffect(() => {
    if (foreclosureQuery.data) {
      const d = foreclosureQuery.data
      setFcPrincipal(d.outstanding_principal)
      setFcAccruedInterest(d.accrued_interest)
      setFcPenaltyPct(d.prepayment_penalty_pct)
      setFcProcessingFee(d.processing_fee)
      setFcCustomCharges(d.other_charges || [])
    }
  }, [foreclosureQuery.data])

  // Calculate derived foreclosure values
  const fcPenaltyAmount = useMemo(
    () => Math.round(fcPrincipal * fcPenaltyPct / 100 * 100) / 100,
    [fcPrincipal, fcPenaltyPct],
  )
  const fcGst = useMemo(
    () => Math.round((fcPenaltyAmount + fcProcessingFee) * 0.18 * 100) / 100,
    [fcPenaltyAmount, fcProcessingFee],
  )
  const fcCustomTotal = useMemo(
    () => fcCustomCharges.reduce((sum, c) => sum + c.amount, 0),
    [fcCustomCharges],
  )
  const fcTotal = useMemo(
    () => Math.round((fcPrincipal + fcAccruedInterest + fcPenaltyAmount + fcProcessingFee + fcGst + fcCustomTotal) * 100) / 100,
    [fcPrincipal, fcAccruedInterest, fcPenaltyAmount, fcProcessingFee, fcGst, fcCustomTotal],
  )

  // Auto-fill settlement amount from foreclosure total
  useEffect(() => {
    if (isForeclosure && fcTotal > 0) {
      setSettlementAmount(String(fcTotal))
    }
  }, [isForeclosure, fcTotal])

  // Build ordered step definitions
  const steps = useMemo(() => {
    const s: string[] = ['reason']
    if (isForeclosure) s.push('foreclosure')
    if (hasLinkedRules) s.push('linked_rules')
    s.push('settlement')
    return s
  }, [isForeclosure, hasLinkedRules])

  const totalSteps = steps.length
  const currentStepName = steps[step - 1]

  const handleClose = () => {
    setStep(1)
    setClosureReason('')
    setClosureNotes('')
    setCancelRecurring(true)
    setSettlementAmount('')
    setFcPrincipal(0)
    setFcAccruedInterest(0)
    setFcPenaltyPct(0)
    setFcProcessingFee(0)
    setFcCustomCharges([])
    onOpenChange(false)
  }

  const handleNext = () => {
    setStep((s) => Math.min(s + 1, totalSteps))
  }

  const handleBack = () => {
    setStep((s) => Math.max(s - 1, 1))
  }

  const buildForeclosureCharges = (): ForeclosureCharges => ({
    outstanding_principal: fcPrincipal,
    accrued_interest: fcAccruedInterest,
    prepayment_penalty: fcPenaltyAmount,
    prepayment_penalty_pct: fcPenaltyPct,
    processing_fee: fcProcessingFee,
    gst: fcGst,
    other_charges: fcCustomCharges,
    total_foreclosure_amount: fcTotal,
  })

  const handleConfirm = () => {
    onConfirm({
      closure_reason: closureReason,
      closure_notes: closureNotes,
      settlement_amount: settlementAmount || undefined,
      cancel_recurring: cancelRecurring,
      ...(isForeclosure ? { foreclosure_charges: buildForeclosureCharges() } : {}),
    })
  }

  const selectedReasonLabel = closureReasons.find(r => r.value === closureReason)?.label || ''

  const formatINR = (n: number) =>
    n.toLocaleString('en-IN', { style: 'currency', currency: 'INR' })

  return (
    <Modal
      open={open}
      onOpenChange={handleClose}
      title={`Close ${instrumentType === 'investment' ? 'Investment' : 'Liability'}`}
      description={instrumentName}
    >
      {/* Step indicator */}
      <div className="flex items-center gap-2 mb-6">
        {Array.from({ length: totalSteps }, (_, i) => (
          <div
            key={i}
            className={`h-2 flex-1 rounded-full ${
              i + 1 <= step ? 'bg-primary-600' : 'bg-gray-200'
            }`}
          />
        ))}
      </div>

      {/* Step: Closure Reason */}
      {currentStepName === 'reason' && (
        <div className="space-y-4">
          <h3 className="text-sm font-medium text-gray-900">Why are you closing this {instrumentType}?</h3>
          <div className="space-y-2">
            {closureReasons.map((reason) => (
              <label
                key={reason.value}
                className={`flex items-center gap-3 rounded-lg border p-3 cursor-pointer transition-colors ${
                  closureReason === reason.value
                    ? 'border-primary-500 bg-primary-50'
                    : 'border-gray-200 hover:border-gray-300'
                }`}
              >
                <input
                  type="radio"
                  name="closure_reason"
                  value={reason.value}
                  checked={closureReason === reason.value}
                  onChange={(e) => setClosureReason(e.target.value)}
                  className="h-4 w-4 text-primary-600 focus:ring-primary-500"
                />
                <span className="text-sm text-gray-900">{reason.label}</span>
              </label>
            ))}
          </div>
          <textarea
            placeholder="Additional notes (optional)"
            value={closureNotes}
            onChange={(e) => setClosureNotes(e.target.value)}
            className="w-full rounded-lg border border-gray-300 px-3 py-2 text-sm focus:outline-none focus:ring-1 focus:border-primary-500 focus:ring-primary-500"
            rows={2}
          />
          <div className="flex justify-end">
            <Button onClick={handleNext} disabled={!closureReason}>
              Next
            </Button>
          </div>
        </div>
      )}

      {/* Step: Foreclosure Charges */}
      {currentStepName === 'foreclosure' && (
        <div className="space-y-4">
          <h3 className="text-sm font-medium text-gray-900">Foreclosure Charges</h3>
          {foreclosureQuery.isLoading ? (
            <div className="py-8 text-center text-sm text-gray-500">Calculating charges...</div>
          ) : (
            <>
              <div className="overflow-hidden rounded-lg border border-gray-200">
                <table className="w-full text-sm">
                  <tbody className="divide-y divide-gray-100">
                    <tr className="bg-gray-50">
                      <td className="px-3 py-2 font-medium text-gray-700">Outstanding Principal</td>
                      <td className="px-3 py-2 text-right text-gray-900">{formatINR(fcPrincipal)}</td>
                    </tr>
                    <tr>
                      <td className="px-3 py-2 font-medium text-gray-700">Accrued Interest</td>
                      <td className="px-3 py-2 text-right text-gray-900">{formatINR(fcAccruedInterest)}</td>
                    </tr>
                    <tr>
                      <td className="px-3 py-2 font-medium text-gray-700">
                        <div className="flex items-center gap-2">
                          <span>Prepayment Penalty</span>
                          <input
                            type="number"
                            step="0.01"
                            min="0"
                            max="100"
                            value={fcPenaltyPct}
                            onChange={(e) => setFcPenaltyPct(parseFloat(e.target.value) || 0)}
                            className="w-16 rounded border border-gray-300 px-1.5 py-0.5 text-xs text-right focus:outline-none focus:ring-1 focus:ring-primary-500"
                          />
                          <span className="text-xs text-gray-500">%</span>
                        </div>
                      </td>
                      <td className="px-3 py-2 text-right text-gray-900">{formatINR(fcPenaltyAmount)}</td>
                    </tr>
                    <tr>
                      <td className="px-3 py-2 font-medium text-gray-700">
                        <div className="flex items-center gap-2">
                          <span>Processing Fee</span>
                        </div>
                      </td>
                      <td className="px-3 py-2 text-right">
                        <input
                          type="number"
                          step="0.01"
                          min="0"
                          value={fcProcessingFee}
                          onChange={(e) => setFcProcessingFee(parseFloat(e.target.value) || 0)}
                          className="w-28 rounded border border-gray-300 px-2 py-0.5 text-sm text-right focus:outline-none focus:ring-1 focus:ring-primary-500"
                        />
                      </td>
                    </tr>
                    <tr>
                      <td className="px-3 py-2 font-medium text-gray-700">GST (18%)</td>
                      <td className="px-3 py-2 text-right text-gray-900">{formatINR(fcGst)}</td>
                    </tr>
                    {fcCustomCharges.map((charge, idx) => (
                      <tr key={idx}>
                        <td className="px-3 py-2">
                          <div className="flex items-center gap-2">
                            <input
                              type="text"
                              value={charge.name}
                              onChange={(e) => {
                                const updated = [...fcCustomCharges]
                                updated[idx] = { ...updated[idx], name: e.target.value }
                                setFcCustomCharges(updated)
                              }}
                              className="flex-1 rounded border border-gray-300 px-2 py-0.5 text-sm focus:outline-none focus:ring-1 focus:ring-primary-500"
                              placeholder="Charge name"
                            />
                            <button
                              type="button"
                              onClick={() => setFcCustomCharges(fcCustomCharges.filter((_, i) => i !== idx))}
                              className="text-red-400 hover:text-red-600 text-xs"
                            >
                              Remove
                            </button>
                          </div>
                        </td>
                        <td className="px-3 py-2 text-right">
                          <input
                            type="number"
                            step="0.01"
                            min="0"
                            value={charge.amount}
                            onChange={(e) => {
                              const updated = [...fcCustomCharges]
                              updated[idx] = { ...updated[idx], amount: parseFloat(e.target.value) || 0 }
                              setFcCustomCharges(updated)
                            }}
                            className="w-28 rounded border border-gray-300 px-2 py-0.5 text-sm text-right focus:outline-none focus:ring-1 focus:ring-primary-500"
                          />
                        </td>
                      </tr>
                    ))}
                  </tbody>
                  <tfoot>
                    <tr className="border-t-2 border-gray-300 bg-gray-50">
                      <td className="px-3 py-2 font-semibold text-gray-900">Total Foreclosure Amount</td>
                      <td className="px-3 py-2 text-right font-semibold text-gray-900">{formatINR(fcTotal)}</td>
                    </tr>
                  </tfoot>
                </table>
              </div>
              <button
                type="button"
                onClick={() => setFcCustomCharges([...fcCustomCharges, { name: '', amount: 0 }])}
                className="text-sm text-primary-600 hover:text-primary-700 font-medium"
              >
                + Add Custom Charge
              </button>
            </>
          )}
          <div className="flex justify-between">
            <Button variant="outline" onClick={handleBack}>Back</Button>
            <Button onClick={handleNext} disabled={foreclosureQuery.isLoading}>Next</Button>
          </div>
        </div>
      )}

      {/* Step: Linked Recurring Rules */}
      {currentStepName === 'linked_rules' && (
        <div className="space-y-4">
          <h3 className="text-sm font-medium text-gray-900">Linked Recurring Rules</h3>
          <p className="text-sm text-gray-500">
            The following recurring rules are linked to this {instrumentType} and will be affected:
          </p>
          <div className="space-y-2">
            {linkedRules.map((rule) => (
              <div key={rule.id} className="flex items-center justify-between rounded-lg border border-gray-200 p-3">
                <div>
                  <p className="text-sm font-medium text-gray-900">{rule.name}</p>
                  <p className="text-xs text-gray-500">{rule.frequency} &middot; {rule.amount}</p>
                </div>
              </div>
            ))}
          </div>
          <label className="flex items-center gap-2 text-sm">
            <input
              type="checkbox"
              checked={cancelRecurring}
              onChange={(e) => setCancelRecurring(e.target.checked)}
              className="h-4 w-4 rounded border-gray-300 text-primary-600 focus:ring-primary-500"
            />
            Cancel these recurring rules
          </label>
          <div className="flex justify-between">
            <Button variant="outline" onClick={handleBack}>Back</Button>
            <Button onClick={handleNext}>Next</Button>
          </div>
        </div>
      )}

      {/* Step: Settlement & Confirmation */}
      {currentStepName === 'settlement' && (
        <div className="space-y-4">
          <h3 className="text-sm font-medium text-gray-900">Settlement & Confirmation</h3>
          <Input
            id="settlement_amount"
            label={instrumentType === 'investment' ? 'Final Redemption/Sale Amount' : 'Final Settlement Amount'}
            type="number"
            step="0.01"
            min="0"
            value={settlementAmount}
            onChange={(e) => setSettlementAmount(e.target.value)}
            placeholder={isForeclosure ? 'Pre-filled from foreclosure charges' : 'Optional — leave blank to skip'}
          />
          <div className="rounded-lg border border-amber-200 bg-amber-50 p-3 text-sm">
            <p className="font-medium text-amber-800">Summary</p>
            <ul className="mt-2 space-y-1 text-amber-700">
              <li>Reason: <strong>{selectedReasonLabel}</strong></li>
              {cancelRecurring && linkedRules.length > 0 && (
                <li>{linkedRules.length} recurring rule(s) will be cancelled</li>
              )}
              {isForeclosure && (
                <li>Foreclosure charges: {formatINR(fcTotal)}</li>
              )}
              {settlementAmount && (
                <li>Settlement of {parseFloat(settlementAmount).toLocaleString('en-IN', { style: 'currency', currency: 'INR' })} will be recorded</li>
              )}
              <li>This {instrumentType} will be moved to archive</li>
            </ul>
          </div>
          <div className="flex justify-between">
            <Button variant="outline" onClick={handleBack}>Back</Button>
            <Button variant="danger" onClick={handleConfirm} loading={isPending}>
              Close {instrumentType === 'investment' ? 'Investment' : 'Liability'}
            </Button>
          </div>
        </div>
      )}
    </Modal>
  )
}
