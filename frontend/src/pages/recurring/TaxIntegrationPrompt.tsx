import { Modal } from '@/components/ui/Modal.tsx'
import { Button } from '@/components/ui/Button.tsx'
import type { RecurringRule } from '@/types/recurring.ts'

interface TaxIntegrationPromptProps {
  open: boolean
  onOpenChange: (open: boolean) => void
  rule: RecurringRule
  onCalculateTax: () => void
  onSkip: () => void
}

export function TaxIntegrationPrompt({ open, onOpenChange, rule, onCalculateTax, onSkip }: TaxIntegrationPromptProps) {
  return (
    <Modal open={open} onOpenChange={onOpenChange} title="Tax Planning" description={rule.name}>
      <div className="space-y-4">
        <p className="text-sm text-gray-600">
          You've added a recurring income of <strong className="text-gray-900">{'\u20B9'}{parseFloat(rule.amount).toLocaleString('en-IN')}/month</strong>.
          Is this your income after tax deductions?
        </p>
        <p className="text-xs text-gray-500">
          If not, I can help you calculate your tax liability, compare old vs new regime,
          and create an automatic tax payment plan.
        </p>
        <div className="flex flex-col gap-2 pt-2">
          <Button variant="primary" onClick={onCalculateTax} className="w-full justify-center">
            Help me calculate tax
          </Button>
          <Button variant="outline" onClick={onSkip} className="w-full justify-center">
            Yes, this is my take-home
          </Button>
          <button onClick={() => onOpenChange(false)} className="text-xs text-gray-400 hover:text-gray-600 transition-colors">
            Skip for now
          </button>
        </div>
      </div>
    </Modal>
  )
}
