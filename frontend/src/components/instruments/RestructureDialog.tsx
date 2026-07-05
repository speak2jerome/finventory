import { useState } from 'react'
import { Modal } from '@/components/ui/Modal.tsx'
import { Button } from '@/components/ui/Button.tsx'
import { Input } from '@/components/ui/Input.tsx'

interface RestructureDialogProps {
  open: boolean
  onOpenChange: (open: boolean) => void
  instrumentType: 'investment' | 'liability'
  instrumentName: string
  currentValues: {
    recurring_amount?: string | null
    expected_return_rate?: string | null
    end_date?: string | null
    emi_amount?: string | null
    interest_rate?: string | null
    tenure_months?: number | null
    frequency?: string | null
    step_up_pct?: string | null
    lender_name?: string | null
  }
  hasLinkedRules: boolean
  onConfirm: (data: Record<string, unknown>) => void
  isPending: boolean
}

export function RestructureDialog({
  open,
  onOpenChange,
  instrumentType,
  instrumentName,
  currentValues,
  hasLinkedRules,
  onConfirm,
  isPending,
}: RestructureDialogProps) {
  const [form, setForm] = useState<Record<string, string>>({})
  const [showBalanceTransfer, setShowBalanceTransfer] = useState(false)

  const handleChange = (field: string, value: string) => {
    setForm((prev) => ({ ...prev, [field]: value }))
  }

  const handleSubmit = () => {
    const data: Record<string, unknown> = {}

    // Common: effective_date
    if (form.effective_date) data.effective_date = form.effective_date

    if (instrumentType === 'investment') {
      if (form.recurring_amount) data.recurring_amount = form.recurring_amount
      if (form.expected_return_rate) data.expected_return_rate = form.expected_return_rate
      if (form.end_date) data.end_date = form.end_date
      if (form.tenure_months) data.tenure_months = parseInt(form.tenure_months)
      if (form.frequency) data.frequency = form.frequency
      if (form.step_up_pct) data.step_up_pct = form.step_up_pct
    } else {
      if (form.emi_amount) data.emi_amount = form.emi_amount
      if (form.interest_rate) data.interest_rate = form.interest_rate
      if (form.tenure_months) data.tenure_months = parseInt(form.tenure_months)
      if (form.top_up_amount) data.top_up_amount = form.top_up_amount

      // Balance transfer
      if (showBalanceTransfer) {
        const bt: Record<string, unknown> = {}
        if (form.bt_new_lender) bt.new_lender = form.bt_new_lender
        if (form.bt_new_rate) bt.new_rate = parseFloat(form.bt_new_rate)
        if (form.bt_processing_fee) bt.processing_fee = parseFloat(form.bt_processing_fee)
        if (Object.keys(bt).length > 0) {
          data.balance_transfer = bt
        }
      }
    }
    onConfirm(data)
  }

  const handleClose = () => {
    setForm({})
    setShowBalanceTransfer(false)
    onOpenChange(false)
  }

  const hasChanges = Object.values(form).some((v) => v !== '' && v !== undefined)

  return (
    <Modal open={open} onOpenChange={handleClose} title="Restructure" description={instrumentName}>
      <div className="space-y-4">
        {instrumentType === 'investment' ? (
          <>
            <div>
              <Input
                id="recurring_amount"
                label={`SIP/Recurring Amount ${currentValues.recurring_amount ? `(Current: ₹${parseFloat(currentValues.recurring_amount).toLocaleString('en-IN')})` : ''}`}
                type="number"
                step="0.01"
                min="0"
                value={form.recurring_amount ?? ''}
                onChange={(e) => handleChange('recurring_amount', e.target.value)}
                placeholder="New amount"
              />
            </div>
            <div>
              <Input
                id="expected_return_rate"
                label={`Expected Return Rate % ${currentValues.expected_return_rate ? `(Current: ${currentValues.expected_return_rate}%)` : ''}`}
                type="number"
                step="0.01"
                min="0"
                max="100"
                value={form.expected_return_rate ?? ''}
                onChange={(e) => handleChange('expected_return_rate', e.target.value)}
                placeholder="New rate"
              />
            </div>
            <div>
              <Input
                id="end_date"
                label={`End Date ${currentValues.end_date ? `(Current: ${currentValues.end_date})` : ''}`}
                type="date"
                value={form.end_date ?? ''}
                onChange={(e) => handleChange('end_date', e.target.value)}
              />
            </div>
            <div>
              <Input
                id="tenure_months"
                label="Tenure (months)"
                type="number"
                min="1"
                value={form.tenure_months ?? ''}
                onChange={(e) => handleChange('tenure_months', e.target.value)}
                placeholder="New tenure in months"
              />
            </div>
            <div>
              <label htmlFor="frequency" className="block text-sm font-medium text-gray-700 mb-1">
                Frequency {currentValues.frequency ? `(Current: ${currentValues.frequency})` : ''}
              </label>
              <select
                id="frequency"
                className="w-full rounded-md border border-gray-300 bg-white px-3 py-2 text-sm shadow-sm focus:border-blue-500 focus:outline-none focus:ring-1 focus:ring-blue-500"
                value={form.frequency ?? ''}
                onChange={(e) => handleChange('frequency', e.target.value)}
              >
                <option value="">Select frequency</option>
                <option value="monthly">Monthly</option>
                <option value="quarterly">Quarterly</option>
                <option value="semi_annual">Semi-Annual</option>
                <option value="annual">Annual</option>
              </select>
            </div>
            <div>
              <Input
                id="step_up_pct"
                label={`Step-up % ${currentValues.step_up_pct ? `(Current: ${currentValues.step_up_pct}%)` : ''}`}
                type="number"
                step="0.01"
                min="0"
                max="100"
                value={form.step_up_pct ?? ''}
                onChange={(e) => handleChange('step_up_pct', e.target.value)}
                placeholder="Annual step-up percentage"
              />
            </div>
          </>
        ) : (
          <>
            <div>
              <Input
                id="emi_amount"
                label={`EMI Amount ${currentValues.emi_amount ? `(Current: ₹${parseFloat(currentValues.emi_amount).toLocaleString('en-IN')})` : ''}`}
                type="number"
                step="0.01"
                min="0"
                value={form.emi_amount ?? ''}
                onChange={(e) => handleChange('emi_amount', e.target.value)}
                placeholder="New EMI"
              />
            </div>
            <div>
              <Input
                id="interest_rate"
                label={`Interest Rate % ${currentValues.interest_rate ? `(Current: ${currentValues.interest_rate}%)` : ''}`}
                type="number"
                step="0.01"
                min="0"
                max="100"
                value={form.interest_rate ?? ''}
                onChange={(e) => handleChange('interest_rate', e.target.value)}
                placeholder="New rate"
              />
            </div>
            <div>
              <Input
                id="tenure_months"
                label={`Tenure (months) ${currentValues.tenure_months ? `(Current: ${currentValues.tenure_months})` : ''}`}
                type="number"
                min="1"
                value={form.tenure_months ?? ''}
                onChange={(e) => handleChange('tenure_months', e.target.value)}
                placeholder="New tenure"
              />
            </div>
            <div>
              <Input
                id="top_up_amount"
                label="Top-up Amount (added to balance)"
                type="number"
                step="0.01"
                min="0"
                value={form.top_up_amount ?? ''}
                onChange={(e) => handleChange('top_up_amount', e.target.value)}
                placeholder="Additional amount"
              />
            </div>

            {/* Balance Transfer Section */}
            <div className="border-t pt-3">
              <label className="flex items-center gap-2 text-sm font-medium text-gray-700 cursor-pointer">
                <input
                  type="checkbox"
                  checked={showBalanceTransfer}
                  onChange={(e) => setShowBalanceTransfer(e.target.checked)}
                  className="rounded border-gray-300 text-blue-600 focus:ring-blue-500"
                />
                Balance Transfer
              </label>
              {showBalanceTransfer && (
                <div className="mt-3 space-y-3 rounded-lg border border-gray-200 bg-gray-50 p-3">
                  <div>
                    <Input
                      id="bt_new_lender"
                      label={`New Lender ${currentValues.lender_name ? `(Current: ${currentValues.lender_name})` : ''}`}
                      type="text"
                      value={form.bt_new_lender ?? ''}
                      onChange={(e) => handleChange('bt_new_lender', e.target.value)}
                      placeholder="New lender name"
                    />
                  </div>
                  <div>
                    <Input
                      id="bt_new_rate"
                      label="New Interest Rate %"
                      type="number"
                      step="0.01"
                      min="0"
                      max="100"
                      value={form.bt_new_rate ?? ''}
                      onChange={(e) => handleChange('bt_new_rate', e.target.value)}
                      placeholder="New rate after transfer"
                    />
                  </div>
                  <div>
                    <Input
                      id="bt_processing_fee"
                      label="Processing Fee"
                      type="number"
                      step="0.01"
                      min="0"
                      value={form.bt_processing_fee ?? ''}
                      onChange={(e) => handleChange('bt_processing_fee', e.target.value)}
                      placeholder="Transfer processing fee"
                    />
                  </div>
                </div>
              )}
            </div>
          </>
        )}

        {/* Effective Date - common for both types */}
        <div className="border-t pt-3">
          <Input
            id="effective_date"
            label="Effective Date"
            type="date"
            value={form.effective_date ?? ''}
            onChange={(e) => handleChange('effective_date', e.target.value)}
          />
        </div>

        {hasLinkedRules && hasChanges && (instrumentType === 'investment' ? form.recurring_amount : form.emi_amount) && (
          <div className="rounded-lg border border-amber-200 bg-amber-50 p-3 text-sm text-amber-700">
            Linked recurring rules will be updated with the new {instrumentType === 'investment' ? 'recurring' : 'EMI'} amount.
          </div>
        )}
      </div>

      <div className="mt-6 flex justify-between">
        <Button variant="outline" onClick={handleClose}>Cancel</Button>
        <Button onClick={handleSubmit} loading={isPending} disabled={!hasChanges}>
          Apply Changes
        </Button>
      </div>
    </Modal>
  )
}
