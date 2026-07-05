import { useEffect, useRef, type ChangeEvent, type ClipboardEvent, type KeyboardEvent } from 'react'

interface OTPInputProps {
  /** Current value (e.g. "123456" or "12" mid-entry). Always digits. */
  value: string
  /** Called whenever the value changes. */
  onChange: (next: string) => void
  /** Called when the user has typed all 6 digits. */
  onComplete?: (value: string) => void
  /** Number of digits — defaults to 6. */
  length?: number
  /** Disable input while a request is in flight. */
  disabled?: boolean
  /** Show error styling on every box (e.g. after a wrong code). */
  error?: boolean
  /** Auto-focus the first box on mount. */
  autoFocus?: boolean
}

/**
 * 6-box one-time code input. Behaviour:
 *  - Auto-advances to the next box on type
 *  - Backspace clears current box and moves back
 *  - Left/Right arrows navigate
 *  - Pasting a 6-digit string fills all boxes at once
 *  - Only digits are accepted; everything else is ignored
 */
export function OTPInput({
  value,
  onChange,
  onComplete,
  length = 6,
  disabled = false,
  error = false,
  autoFocus = false,
}: OTPInputProps) {
  const inputs = useRef<Array<HTMLInputElement | null>>([])

  useEffect(() => {
    if (autoFocus) inputs.current[0]?.focus()
  }, [autoFocus])

  // Notify parent when complete (every value change)
  useEffect(() => {
    if (value.length === length && onComplete) {
      onComplete(value)
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [value])

  const setDigit = (index: number, digit: string) => {
    const sanitized = digit.replace(/\D/g, '').slice(0, 1)
    const chars = value.padEnd(length, ' ').split('')
    chars[index] = sanitized || ' '
    const next = chars.join('').replace(/\s+$/g, '')
    onChange(next)
    if (sanitized && index < length - 1) {
      inputs.current[index + 1]?.focus()
    }
  }

  const handleChange = (index: number) => (e: ChangeEvent<HTMLInputElement>) => {
    const raw = e.target.value
    if (raw.length > 1) {
      // Pasted multiple chars into a single box — distribute them
      const digits = raw.replace(/\D/g, '').slice(0, length - index)
      const chars = value.padEnd(length, ' ').split('')
      for (let i = 0; i < digits.length; i++) {
        chars[index + i] = digits[i]
      }
      const next = chars.join('').replace(/\s+$/g, '')
      onChange(next)
      const focusTarget = Math.min(index + digits.length, length - 1)
      inputs.current[focusTarget]?.focus()
      return
    }
    setDigit(index, raw)
  }

  const handleKeyDown = (index: number) => (e: KeyboardEvent<HTMLInputElement>) => {
    if (e.key === 'Backspace') {
      const chars = value.split('')
      if (chars[index]) {
        // Clear current box
        chars[index] = ''
        onChange(chars.join(''))
      } else if (index > 0) {
        // Move back and clear previous
        const prev = chars.slice()
        prev[index - 1] = ''
        onChange(prev.join(''))
        inputs.current[index - 1]?.focus()
      }
      e.preventDefault()
    } else if (e.key === 'ArrowLeft' && index > 0) {
      inputs.current[index - 1]?.focus()
      e.preventDefault()
    } else if (e.key === 'ArrowRight' && index < length - 1) {
      inputs.current[index + 1]?.focus()
      e.preventDefault()
    }
  }

  const handlePaste = (e: ClipboardEvent<HTMLInputElement>) => {
    const pasted = e.clipboardData.getData('text').replace(/\D/g, '').slice(0, length)
    if (!pasted) return
    onChange(pasted)
    const focusTarget = Math.min(pasted.length, length - 1)
    inputs.current[focusTarget]?.focus()
    e.preventDefault()
  }

  return (
    <div className="flex justify-center gap-2 sm:gap-3" role="group" aria-label="One-time verification code">
      {Array.from({ length }).map((_, i) => (
        <input
          key={i}
          ref={(el) => { inputs.current[i] = el }}
          type="text"
          inputMode="numeric"
          autoComplete="one-time-code"
          maxLength={length}
          value={value[i] ?? ''}
          onChange={handleChange(i)}
          onKeyDown={handleKeyDown(i)}
          onPaste={handlePaste}
          disabled={disabled}
          aria-label={`Digit ${i + 1}`}
          className={
            'h-12 w-10 rounded-lg border text-center text-xl font-semibold tabular-nums focus:outline-none focus:ring-2 sm:h-14 sm:w-12 sm:text-2xl ' +
            (error
              ? 'border-danger-500 text-danger-700 focus:border-danger-500 focus:ring-danger-200'
              : 'border-gray-300 text-gray-900 focus:border-primary-500 focus:ring-primary-200') +
            (disabled ? ' bg-gray-50 opacity-60' : ' bg-white')
          }
        />
      ))}
    </div>
  )
}
