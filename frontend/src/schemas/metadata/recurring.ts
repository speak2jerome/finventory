import { z } from 'zod'
import type { RecurringCategory } from '@/types/recurring.ts'

const salarySchema = z.object({
  employer_name: z.string().optional(),
  basic_salary: z.coerce.number().min(0).optional(),
  hra: z.coerce.number().min(0).optional(),
  special_allowance: z.coerce.number().min(0).optional(),
  pf_deduction: z.coerce.number().min(0).optional(),
  professional_tax: z.coerce.number().min(0).optional(),
  tds: z.coerce.number().min(0).optional(),
})

const rentSchema = z.object({
  landlord_name: z.string().optional(),
  property_address: z.string().optional(),
  hra_exemption_claimed: z.boolean().default(false),
})

const emiSchema = z.object({
  linked_liability_id: z.string().optional(),
  auto_record_payment: z.boolean().default(true),
})

const sipMetaSchema = z.object({
  linked_investment_id: z.string().optional(),
  auto_record_buy: z.boolean().default(true),
})

const insurancePremiumSchema = z.object({
  insurer: z.string().optional(),
  policy_number: z.string().optional(),
  policy_type: z.enum(['term_life', 'health', 'motor', 'home', 'ulip', 'endowment', 'other']).optional(),
  sum_assured: z.coerce.number().min(0).optional(),
  tax_section: z.enum(['80C', '80D', 'none']).default('none'),
})

const emptySchema = z.object({})

export const recurringMetadataSchemas: Record<RecurringCategory, z.ZodType> = {
  salary: salarySchema,
  rent: rentSchema,
  emi: emiSchema,
  sip: sipMetaSchema,
  insurance_premium: insurancePremiumSchema,
  utility: emptySchema,
  subscription: emptySchema,
  tax_payment: emptySchema,
  maintenance: emptySchema,
  other: emptySchema,
  freelance: emptySchema,
  business_income: emptySchema,
  rental_income: emptySchema,
  dividend_income: emptySchema,
  interest_income: emptySchema,
  capital_gains: emptySchema,
  pension: emptySchema,
}
