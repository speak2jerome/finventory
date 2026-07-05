import { z } from 'zod'
import type { InvestmentType } from '@/types/investment.ts'

const stockSchema = z.object({
  ticker_symbol: z.string().optional(),
  exchange: z.enum(['BSE', 'NSE', 'OTHER']).default('NSE'),
  sector: z.string().optional(),
  quantity: z.coerce.number().min(0),
  avg_buy_price: z.coerce.number().min(0),
  current_price: z.coerce.number().min(0).optional(),
  demat_account: z.string().optional(),
  holding_type: z.enum(['delivery', 'intraday']).default('delivery'),
})

const mutualFundSchema = z.object({
  fund_house: z.string().optional(),
  scheme_name: z.string().optional(),
  folio_number: z.string().optional(),
  fund_category: z.enum(['equity', 'debt', 'hybrid', 'solution_oriented', 'other']).optional(),
  nav: z.coerce.number().min(0).optional(),
  units: z.coerce.number().min(0),
  purchase_nav: z.coerce.number().min(0).optional(),
  is_direct: z.boolean().default(true),
  is_growth: z.boolean().default(true),
})

const sipSchema = z.object({
  fund_house: z.string().optional(),
  scheme_name: z.string().optional(),
  folio_number: z.string().optional(),
  fund_category: z.enum(['equity', 'debt', 'hybrid', 'solution_oriented', 'other']).optional(),
  sip_amount: z.coerce.number().min(100),
  sip_date: z.coerce.number().int().min(1).max(28),
  total_installments: z.coerce.number().int().min(1).optional(),
  completed_installments: z.coerce.number().int().min(0).default(0),
  units_accumulated: z.coerce.number().min(0).default(0),
  nav: z.coerce.number().min(0).optional(),
  step_up_pct: z.coerce.number().min(0).max(100).optional(),
})

const fixedDepositSchema = z.object({
  bank_name: z.string().optional(),
  fd_number: z.string().optional(),
  deposit_amount: z.coerce.number().min(0),
  interest_rate: z.coerce.number().min(0).max(25),
  compounding_frequency: z.enum(['monthly', 'quarterly', 'semi_annual', 'annual']).default('quarterly'),
  tenure_months: z.coerce.number().int().min(1),
  maturity_date: z.string().optional(),
  maturity_amount: z.coerce.number().min(0).optional(),
  is_tax_saver: z.boolean().default(false),
  auto_renew: z.boolean().default(false),
  is_cumulative: z.boolean().default(true),
})

const recurringDepositSchema = z.object({
  bank_name: z.string().optional(),
  rd_number: z.string().optional(),
  monthly_deposit: z.coerce.number().min(0),
  interest_rate: z.coerce.number().min(0).max(25),
  tenure_months: z.coerce.number().int().min(1),
  maturity_date: z.string().optional(),
  maturity_amount: z.coerce.number().min(0).optional(),
  installments_paid: z.coerce.number().int().min(0).default(0),
})

const ppfSchema = z.object({
  account_number: z.string().optional(),
  bank_name: z.string().optional(),
  financial_year_contribution: z.coerce.number().min(0).max(150000).default(0),
  opening_balance: z.coerce.number().min(0).default(0),
  interest_rate: z.coerce.number().min(0).default(7.1),
  maturity_date: z.string().optional(),
  year_of_opening: z.coerce.number().int().optional(),
  extension_blocks: z.coerce.number().int().min(0).default(0),
})

const epfSchema = z.object({
  uan: z.string().optional(),
  employer_name: z.string().optional(),
  employee_contribution_rate: z.coerce.number().min(0).max(100).default(12),
  employer_contribution_rate: z.coerce.number().min(0).max(100).default(3.67),
  basic_salary: z.coerce.number().min(0).optional(),
  interest_rate: z.coerce.number().min(0).default(8.25),
  total_employee_share: z.coerce.number().min(0).default(0),
  total_employer_share: z.coerce.number().min(0).default(0),
})

const npsSchema = z.object({
  pran: z.string().optional(),
  tier: z.enum(['tier1', 'tier2']).default('tier1'),
  fund_manager: z.string().optional(),
  allocation: z.string().optional(),
  employer_contribution: z.coerce.number().min(0).default(0),
  employee_contribution: z.coerce.number().min(0).default(0),
})

const ssySchema = z.object({
  account_number: z.string().optional(),
  beneficiary_name: z.string().min(1),
  beneficiary_dob: z.string(),
  interest_rate: z.coerce.number().min(0).default(8.2),
  financial_year_contribution: z.coerce.number().min(250).max(150000).default(0),
  year_of_opening: z.coerce.number().int().optional(),
})

const scssSchema = z.object({
  account_number: z.string().optional(),
  bank_name: z.string().optional(),
  deposit_amount: z.coerce.number().min(0).max(3000000),
  interest_rate: z.coerce.number().min(0).default(8.2),
  quarterly_interest: z.coerce.number().min(0).optional(),
  maturity_date: z.string().optional(),
})

const nscSchema = z.object({
  certificate_number: z.string().optional(),
  deposit_amount: z.coerce.number().min(0),
  interest_rate: z.coerce.number().min(0).default(7.7),
  maturity_date: z.string().optional(),
  maturity_amount: z.coerce.number().min(0).optional(),
})

const kvpSchema = z.object({
  certificate_number: z.string().optional(),
  deposit_amount: z.coerce.number().min(0),
  doubling_period_months: z.coerce.number().int().min(1).default(115),
  maturity_amount: z.coerce.number().min(0).optional(),
  maturity_date: z.string().optional(),
})

const sgbSchema = z.object({
  series: z.string().optional(),
  units_grams: z.coerce.number().min(0),
  issue_price: z.coerce.number().min(0),
  current_gold_price: z.coerce.number().min(0).optional(),
  interest_rate: z.coerce.number().min(0).default(2.5),
  maturity_date: z.string().optional(),
  demat_held: z.boolean().default(true),
})

const digitalGoldSchema = z.object({
  provider: z.enum(['augmont', 'safegold', 'mmtc_pamp', 'other']).optional(),
  grams: z.coerce.number().min(0),
  avg_buy_price_per_gram: z.coerce.number().min(0),
  current_price_per_gram: z.coerce.number().min(0).optional(),
  vault_location: z.string().optional(),
})

const realEstateSchema = z.object({
  property_type: z.enum(['residential', 'commercial', 'land', 'reit_unit']),
  address: z.string().optional(),
  area_sqft: z.coerce.number().min(0).optional(),
  purchase_price: z.coerce.number().min(0),
  current_market_value: z.coerce.number().min(0).optional(),
  stamp_duty_paid: z.coerce.number().min(0).default(0),
  registration_charges: z.coerce.number().min(0).default(0),
  loan_linked: z.boolean().default(false),
  rental_income_monthly: z.coerce.number().min(0).default(0),
  property_tax_annual: z.coerce.number().min(0).default(0),
  maintenance_monthly: z.coerce.number().min(0).default(0),
  is_self_occupied: z.boolean().default(false),
})

const ulipSchema = z.object({
  insurer: z.string().optional(),
  policy_number: z.string().optional(),
  sum_assured: z.coerce.number().min(0),
  premium_amount: z.coerce.number().min(0),
  premium_frequency: z.enum(['monthly', 'quarterly', 'semi_annual', 'annual']).optional(),
  fund_value: z.coerce.number().min(0).optional(),
  lock_in_years: z.coerce.number().int().min(0).default(5),
  mortality_charges: z.coerce.number().min(0).default(0),
  fund_allocation: z.string().optional(),
})

const bondSchema = z.object({
  issuer: z.string().min(1),
  isin: z.string().optional(),
  face_value: z.coerce.number().min(0),
  coupon_rate: z.coerce.number().min(0),
  coupon_frequency: z.enum(['monthly', 'quarterly', 'semi_annual', 'annual']).optional(),
  purchase_price: z.coerce.number().min(0),
  current_market_price: z.coerce.number().min(0).optional(),
  maturity_date: z.string(),
  credit_rating: z.string().optional(),
  is_tax_free: z.boolean().default(false),
  units: z.coerce.number().int().min(1).default(1),
})

const reitInvitSchema = z.object({
  units: z.coerce.number().min(0),
  avg_buy_price: z.coerce.number().min(0),
  current_price: z.coerce.number().min(0).optional(),
  distribution_yield: z.coerce.number().min(0).optional(),
  exchange: z.enum(['BSE', 'NSE']).optional(),
})

const p2pLendingSchema = z.object({
  platform: z.string().min(1),
  borrower_count: z.coerce.number().int().min(0).optional(),
  expected_return_rate: z.coerce.number().min(0).optional(),
  tenure_months: z.coerce.number().int().min(1).optional(),
  principal_deployed: z.coerce.number().min(0),
  interest_earned: z.coerce.number().min(0).default(0),
  defaults_amount: z.coerce.number().min(0).default(0),
})

const cryptoSchema = z.object({
  coin_symbol: z.string().min(1),
  exchange: z.string().optional(),
  quantity: z.coerce.number().min(0),
  avg_buy_price: z.coerce.number().min(0),
  current_price: z.coerce.number().min(0).optional(),
  wallet_type: z.enum(['exchange', 'hot_wallet', 'cold_wallet']).optional(),
})

export const investmentMetadataSchemas: Record<InvestmentType, z.ZodType> = {
  stock: stockSchema,
  mutual_fund: mutualFundSchema,
  sip: sipSchema,
  fixed_deposit: fixedDepositSchema,
  recurring_deposit: recurringDepositSchema,
  ppf: ppfSchema,
  epf: epfSchema,
  nps: npsSchema,
  ssy: ssySchema,
  scss: scssSchema,
  nsc: nscSchema,
  kvp: kvpSchema,
  sgb: sgbSchema,
  digital_gold: digitalGoldSchema,
  real_estate: realEstateSchema,
  ulip: ulipSchema,
  corporate_bond: bondSchema,
  govt_bond: bondSchema,
  reit: reitInvitSchema,
  invit: reitInvitSchema,
  p2p_lending: p2pLendingSchema,
  crypto: cryptoSchema,
}

export type StockMetadata = z.infer<typeof stockSchema>
export type MutualFundMetadata = z.infer<typeof mutualFundSchema>
export type SipMetadata = z.infer<typeof sipSchema>
export type FixedDepositMetadata = z.infer<typeof fixedDepositSchema>
