import { useState } from 'react'
import { Modal } from '@/components/ui/Modal.tsx'
import { Button } from '@/components/ui/Button.tsx'
import { Input } from '@/components/ui/Input.tsx'
import { useCCPayment } from '@/hooks/useLiabilities.ts'
import { formatCurrency } from '@/lib/formatters.ts'
import type { CCStatement } from '@/types/liability.ts'

interface CCPayBillDialogProps {
  open: boolean
  onOpenChange: (open: boolean) => void
  liabilityId: string
  liabilityName: string
  currentBalance: number
  latestStatement?: CCStatement | null
}

export function CCPayBillDialog({ open, onOpenChange, liabilityId, liabilityName, currentBalance, latestStatement }: CCPayBillDialogProps) {
  const payMutation = useCCPayment()
  const [paymentType, setPaymentType] = useState<'full' | 'minimum' | 'custom'>('full')
  const [customAmount, setCustomAmount] = useState('')

  const totalDue = latestStatement ? parseFloat(latestStatement.total_due) : currentBalance
  const minimumDue = latestStatement ? parseFloat(latestStatement.minimum_due) : Math.max(currentBalance * 0.05, 100)
  const emiComponent = latestStatement ? parseFloat(latestStatement.emi_component) : 0
  const regularComponent = latestStatement ? parseFloat(latestStatement.regular_component) : totalDue

  const paymentAmount = paymentType === 'full' ? totalDue : paymentType === 'minimum' ? minimumDue : parseFloat(customAmount) || 0

  const handlePay = () => {
    payMutation.mutate(
      {
        id: liabilityId,
        data: {
          amount: String(paymentAmount),
          date: new Date().toISOString().split('T')[0],
          statement_id: latestStatement?.id,
          payment_type: paymentType,
        },
      },
      { onSuccess: () => onOpenChange(false) },
    )
  }

  return (
    <Modal open={open} onOpenChange={onOpenChange} title="Pay Credit Card Bill" description={liabilityName}>
      <div className="space-y-4">
        {/* Bill breakdown */}
        <div className="rounded-lg border border-gray-200 p-4 space-y-2">
          <div className="flex justify-between text-sm">
            <span className="text-gray-500">Regular Charges</span>
            <span className="font-medium">{formatCurrency(regularComponent)}</span>
          </div>
          {emiComponent > 0 && (
            <div className="flex justify-between text-sm">
              <span className="text-gray-500">EMI Installments</span>
              <span className="font-medium">{formatCurrency(emiComponent)}</span>
            </div>
          )}
          <div className="flex justify-between text-sm font-semibold border-t pt-2">
            <span>Total Due</span>
            <span>{formatCurrency(totalDue)}</span>
          </div>
          <div className="flex justify-between text-sm text-amber-600">
            <span>Minimum Due</span>
            <span>{formatCurrency(minimumDue)}</span>
          </div>
        </div>

        {/* Payment options */}
        <div className="space-y-2">
          {[
            { value: 'full' as const, label: 'Full Payment', amount: totalDue },
            { value: 'minimum' as const, label: 'Minimum Due', amount: minimumDue },
            { value: 'custom' as const, label: 'Custom Amount', amount: null },
          ].map((opt) => (
            <label
              key={opt.value}
              className={`flex items-center justify-between gap-3 rounded-lg border p-3 cursor-pointer transition-colors ${
                paymentType === opt.value ? 'border-primary-500 bg-primary-50' : 'border-gray-200 hover:border-gray-300'
              }`}
            >
              <div className="flex items-center gap-3">
                <input
                  type="radio"
                  name="payment_type"
                  value={opt.value}
                  checked={paymentType === opt.value}
                  onChange={() => setPaymentType(opt.value)}
                  className="h-4 w-4 text-primary-600"
                />
                <span className="text-sm font-medium text-gray-900">{opt.label}</span>
              </div>
              {opt.amount !== null && (
                <span className="text-sm font-medium text-gray-700">{formatCurrency(opt.amount)}</span>
              )}
            </label>
          ))}
        </div>

        {paymentType === 'custom' && (
          <Input
            id="custom-amount"
            label="Payment Amount"
            type="number"
            step="0.01"
            min="1"
            value={customAmount}
            onChange={(e) => setCustomAmount(e.target.value)}
            placeholder="Enter amount"
          />
        )}

        {paymentType === 'minimum' && (
          <p className="text-xs text-amber-600">
            Paying only minimum due will result in interest charges on the remaining balance.
          </p>
        )}
      </div>

      <div className="mt-6 flex justify-between">
        <Button variant="outline" onClick={() => onOpenChange(false)}>Cancel</Button>
        <Button onClick={handlePay} loading={payMutation.isPending} disabled={paymentAmount <= 0}>
          Pay {formatCurrency(paymentAmount)}
        </Button>
      </div>
    </Modal>
  )
}
