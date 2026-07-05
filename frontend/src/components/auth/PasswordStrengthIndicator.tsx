import { Check, X } from 'lucide-react'

interface PasswordStrengthIndicatorProps {
  password: string
}

const CHECKS = [
  { label: 'At least 10 characters', test: (pw: string) => pw.length >= 10 },
  { label: 'One uppercase letter', test: (pw: string) => /[A-Z]/.test(pw) },
  { label: 'One lowercase letter', test: (pw: string) => /[a-z]/.test(pw) },
  { label: 'One digit', test: (pw: string) => /\d/.test(pw) },
  { label: 'One special character', test: (pw: string) => /[!@#$%^&*()_+\-=\[\]{}|;':\",./<>?]/.test(pw) },
]

export function PasswordStrengthIndicator({ password }: PasswordStrengthIndicatorProps) {
  if (!password) return null

  const results = CHECKS.map(c => ({ ...c, passed: c.test(password) }))
  const score = results.filter(r => r.passed).length
  const pct = (score / CHECKS.length) * 100
  const color = score <= 2 ? 'bg-red-500' : score <= 3 ? 'bg-amber-500' : 'bg-green-500'
  const label = score <= 2 ? 'Weak' : score <= 3 ? 'Fair' : score === 4 ? 'Good' : 'Strong'

  return (
    <div className="mt-2 space-y-2">
      <div className="flex items-center gap-2">
        <div className="h-2 flex-1 overflow-hidden rounded-full bg-gray-200">
          <div className={`h-full rounded-full transition-all ${color}`} style={{ width: `${pct}%` }} />
        </div>
        <span className={`text-xs font-medium ${score <= 2 ? 'text-red-600' : score <= 3 ? 'text-amber-600' : 'text-green-600'}`}>
          {label}
        </span>
      </div>
      <div className="grid grid-cols-1 gap-1">
        {results.map((r, i) => (
          <div key={i} className="flex items-center gap-1.5 text-xs">
            {r.passed ? (
              <Check className="h-3.5 w-3.5 text-green-500" />
            ) : (
              <X className="h-3.5 w-3.5 text-gray-300" />
            )}
            <span className={r.passed ? 'text-green-700' : 'text-gray-500'}>{r.label}</span>
          </div>
        ))}
      </div>
    </div>
  )
}
