import { z } from 'zod'
import type { LiabilityType } from '@/types/liability.ts'

const homeLoanSchema = z.object({
  property_address: z.string().optional(),
  property_type: z.enum(['residential', 'commercial']).optional(),
  is_self_occupied: z.boolean().default(true),
  co_borrower: z.string().optional(),
  loan_account_number: z.string().optional(),
  is_floating_rate: z.boolean().default(true),
  benchmark_rate: z.enum(['repo_linked', 'mclr', 'bplr', 'fixed']).default('repo_linked'),
  spread_rate: z.coerce.number().min(0).optional(),
  sanction_amount: z.coerce.number().min(0).optional(),
  disbursed_amount: z.coerce.number().min(0).optional(),
  possession_date: z.string().optional(),
  is_under_construction: z.boolean().default(false),
  pre_emi_interest: z.coerce.number().min(0).default(0),
})

const lapSchema = z.object({
  property_address: z.string().optional(),
  property_value: z.coerce.number().min(0).optional(),
  ltv_ratio: z.coerce.number().min(0).max(100).optional(),
  loan_account_number: z.string().optional(),
  is_floating_rate: z.boolean().default(true),
  purpose: z.enum(['business', 'personal', 'education', 'medical', 'other']).optional(),
})

const vehicleLoanSchema = z.object({
  vehicle_type: z.enum(['two_wheeler', 'car', 'commercial']),
  vehicle_make: z.string().optional(),
  vehicle_model: z.string().optional(),
  registration_number: z.string().optional(),
  is_new: z.boolean().default(true),
  loan_account_number: z.string().optional(),
  dealer_name: z.string().optional(),
  down_payment: z.coerce.number().min(0).default(0),
  is_ev: z.boolean().default(false),
})

const educationLoanSchema = z.object({
  institution: z.string().optional(),
  course: z.string().optional(),
  student_name: z.string().optional(),
  is_domestic: z.boolean().default(true),
  moratorium_months: z.coerce.number().int().min(0).default(12),
  moratorium_end_date: z.string().optional(),
  loan_account_number: z.string().optional(),
  is_collateral_free: z.boolean().default(false),
})

const personalLoanSchema = z.object({
  purpose: z.string().optional(),
  loan_account_number: z.string().optional(),
  processing_fee: z.coerce.number().min(0).default(0),
  prepayment_penalty_pct: z.coerce.number().min(0).max(100).default(0),
  is_top_up: z.boolean().default(false),
})

const goldLoanSchema = z.object({
  gold_weight_grams: z.coerce.number().min(0),
  gold_purity: z.enum(['24k', '22k', '18k']).optional(),
  pledged_value: z.coerce.number().min(0).optional(),
  ltv_ratio: z.coerce.number().min(0).max(100).optional(),
  loan_account_number: z.string().optional(),
  is_bullet_repayment: z.boolean().default(false),
})

const creditCardSchema = z.object({
  card_issuer: z.string().optional(),
  card_last_four: z.string().optional(),
  credit_limit: z.coerce.number().min(0).optional(),
  minimum_payment_pct: z.coerce.number().min(0).max(100).default(5),
  billing_cycle_date: z.coerce.number().int().min(1).max(28).optional(),
  annual_fee: z.coerce.number().min(0).default(0),
  has_emi_conversion: z.boolean().default(false),
})

const bnplSchema = z.object({
  provider: z.string().min(1),
  merchant: z.string().optional(),
  total_installments: z.coerce.number().int().min(1),
  installments_paid: z.coerce.number().int().min(0).default(0),
  installment_amount: z.coerce.number().min(0),
  has_interest: z.boolean().default(false),
  late_fee: z.coerce.number().min(0).default(0),
})

const loanAgainstSecuritiesSchema = z.object({
  pledged_securities: z.string().optional(),
  pledged_value: z.coerce.number().min(0).optional(),
  ltv_ratio: z.coerce.number().min(0).max(100).optional(),
  margin_call_threshold: z.coerce.number().min(0).max(100).optional(),
  loan_account_number: z.string().optional(),
  is_overdraft: z.boolean().default(false),
})

const informalSchema = z.object({
  lender_relationship: z.string().optional(),
  has_written_agreement: z.boolean().default(false),
  repayment_terms: z.string().optional(),
})

const emptySchema = z.object({})

export const liabilityMetadataSchemas: Record<LiabilityType, z.ZodType> = {
  home_loan: homeLoanSchema,
  lap: lapSchema,
  vehicle_loan: vehicleLoanSchema,
  education_loan: educationLoanSchema,
  personal_loan: personalLoanSchema,
  gold_loan: goldLoanSchema,
  credit_card: creditCardSchema,
  bnpl: bnplSchema,
  loan_against_securities: loanAgainstSecuritiesSchema,
  informal: informalSchema,
  other: emptySchema,
}
