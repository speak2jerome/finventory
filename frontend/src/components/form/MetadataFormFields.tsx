/**
 * Dynamic form fields renderer for instrument-specific metadata.
 *
 * Given a schema definition (from the backend metadata_schemas), renders
 * the appropriate form inputs for each field.
 */

// Field definition matching backend schema structure
export interface MetadataFieldDef {
  type: 'string' | 'decimal' | 'integer' | 'boolean' | 'date' | 'choice'
  required?: boolean
  default?: unknown
  label: string
  help_text?: string
  choices?: string[]
  min?: number
  max?: number
}

export type MetadataSchema = Record<string, MetadataFieldDef>

interface MetadataFormFieldsProps {
  schema: MetadataSchema
  values: Record<string, unknown>
  onChange: (field: string, value: unknown) => void
  errors?: Record<string, string>
}

// Label maps for choice values (for display purposes)
const CHOICE_LABELS: Record<string, string> = {
  BSE: 'BSE',
  NSE: 'NSE',
  OTHER: 'Other',
  delivery: 'Delivery',
  intraday: 'Intraday',
  equity: 'Equity',
  debt: 'Debt',
  hybrid: 'Hybrid',
  solution_oriented: 'Solution Oriented',
  other: 'Other',
  monthly: 'Monthly',
  quarterly: 'Quarterly',
  semi_annual: 'Semi-Annual',
  annual: 'Annual',
  tier1: 'Tier 1',
  tier2: 'Tier 2',
  residential: 'Residential',
  commercial: 'Commercial',
  land: 'Land',
  reit_unit: 'REIT Unit',
  repo_linked: 'Repo Linked',
  mclr: 'MCLR',
  bplr: 'BPLR',
  fixed: 'Fixed',
  business: 'Business',
  personal: 'Personal',
  education: 'Education',
  medical: 'Medical',
  two_wheeler: 'Two Wheeler',
  car: 'Car',
  '24k': '24K',
  '22k': '22K',
  '18k': '18K',
  augmont: 'Augmont',
  safegold: 'SafeGold',
  mmtc_pamp: 'MMTC-PAMP',
  exchange: 'Exchange',
  hot_wallet: 'Hot Wallet',
  cold_wallet: 'Cold Wallet',
  avalanche: 'Avalanche (Highest Rate First)',
  snowball: 'Snowball (Lowest Balance First)',
  term_life: 'Term Life',
  health: 'Health',
  motor: 'Motor',
  home: 'Home',
  ulip: 'ULIP',
  endowment: 'Endowment',
  '80C': 'Section 80C',
  '80D': 'Section 80D',
  none: 'None',
  school: 'School',
  undergraduate: 'Undergraduate',
  postgraduate: 'Postgraduate',
  abroad: 'Study Abroad',
}

function getChoiceLabel(value: string): string {
  return CHOICE_LABELS[value] || value.replaceAll('_', ' ').replace(/\b\w/g, c => c.toUpperCase())
}

export default function MetadataFormFields({
  schema,
  values,
  onChange,
  errors,
}: MetadataFormFieldsProps) {
  if (!schema || Object.keys(schema).length === 0) {
    return null
  }

  return (
    <div className="space-y-4">
      <h3 className="text-sm font-semibold text-gray-700 border-b border-gray-200 pb-2">
        Type-Specific Details
      </h3>
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {Object.entries(schema).map(([fieldName, fieldDef]) => (
          <FieldRenderer
            key={fieldName}
            fieldName={fieldName}
            fieldDef={fieldDef}
            value={values[fieldName]}
            onChange={(val) => onChange(fieldName, val)}
            error={errors?.[fieldName]}
          />
        ))}
      </div>
    </div>
  )
}

interface FieldRendererProps {
  fieldName: string
  fieldDef: MetadataFieldDef
  value: unknown
  onChange: (value: unknown) => void
  error?: string
}

function FieldRenderer({ fieldName, fieldDef, value, onChange, error }: FieldRendererProps) {
  const { type, label, required, help_text, choices, min, max } = fieldDef

  const baseInputClass =
    'w-full rounded-lg border px-3 py-2 text-sm transition-colors focus:outline-none focus:ring-1 border-gray-300 bg-white focus:border-primary-500 focus:ring-primary-500'
  const errorClass = error
    ? ' border-danger-500 focus:border-danger-500 focus:ring-danger-500'
    : ''

  if (type === 'boolean') {
    return (
      <div className="flex items-center gap-2 col-span-1">
        <input
          type="checkbox"
          id={fieldName}
          checked={Boolean(value)}
          onChange={(e) => onChange(e.target.checked)}
          className="h-4 w-4 rounded border-gray-300 text-primary-600 focus:ring-primary-500"
        />
        <label htmlFor={fieldName} className="text-sm text-gray-700">
          {label}
          {required && <span className="text-danger-500 ml-1">*</span>}
        </label>
      </div>
    )
  }

  if (type === 'choice' && choices) {
    return (
      <div className="col-span-1">
        <label htmlFor={fieldName} className="block text-sm font-medium text-gray-700 mb-1">
          {label}
          {required && <span className="text-danger-500 ml-1">*</span>}
        </label>
        <select
          id={fieldName}
          value={String(value ?? '')}
          onChange={(e) => onChange(e.target.value)}
          className={baseInputClass + errorClass}
          required={required}
        >
          <option value="">Select...</option>
          {choices.map((c) => (
            <option key={c} value={c}>
              {getChoiceLabel(c)}
            </option>
          ))}
        </select>
        {help_text && <p className="mt-1 text-xs text-gray-500">{help_text}</p>}
        {error && <p className="mt-1 text-xs text-danger-600">{error}</p>}
      </div>
    )
  }

  if (type === 'date') {
    return (
      <div className="col-span-1">
        <label htmlFor={fieldName} className="block text-sm font-medium text-gray-700 mb-1">
          {label}
          {required && <span className="text-danger-500 ml-1">*</span>}
        </label>
        <input
          type="date"
          id={fieldName}
          value={String(value ?? '')}
          onChange={(e) => onChange(e.target.value)}
          className={baseInputClass + errorClass}
          required={required}
        />
        {help_text && <p className="mt-1 text-xs text-gray-500">{help_text}</p>}
        {error && <p className="mt-1 text-xs text-danger-600">{error}</p>}
      </div>
    )
  }

  // decimal, integer, string
  const inputType = type === 'decimal' || type === 'integer' ? 'number' : 'text'
  const step = type === 'decimal' ? '0.01' : type === 'integer' ? '1' : undefined

  return (
    <div className="col-span-1">
      <label htmlFor={fieldName} className="block text-sm font-medium text-gray-700 mb-1">
        {label}
        {required && <span className="text-danger-500 ml-1">*</span>}
      </label>
      <input
        type={inputType}
        id={fieldName}
        value={value != null ? String(value) : ''}
        onChange={(e) => {
          const val = e.target.value
          if (type === 'decimal') onChange(val ? parseFloat(val) : undefined)
          else if (type === 'integer') onChange(val ? parseInt(val, 10) : undefined)
          else onChange(val || undefined)
        }}
        className={baseInputClass + errorClass}
        required={required}
        min={min}
        max={max}
        step={step}
        placeholder={label}
      />
      {help_text && <p className="mt-1 text-xs text-gray-500">{help_text}</p>}
      {error && <p className="mt-1 text-xs text-danger-600">{error}</p>}
    </div>
  )
}
