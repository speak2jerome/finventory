import { z } from 'zod'
import type { GoalType } from '@/types/goal.ts'

const emergencyFundSchema = z.object({
  months_of_expenses: z.coerce.number().int().min(1).max(24).default(6),
  monthly_expense_estimate: z.coerce.number().min(0).optional(),
  auto_calculate_target: z.boolean().default(true),
})

const retirementSchema = z.object({
  target_age: z.coerce.number().int().min(30).max(100),
  current_age: z.coerce.number().int().min(18).max(100),
  desired_monthly_income: z.coerce.number().min(0),
  expected_inflation: z.coerce.number().min(0).max(20).default(6),
  expected_return_pre: z.coerce.number().min(0).max(30).default(12),
  expected_return_post: z.coerce.number().min(0).max(20).default(8),
  life_expectancy: z.coerce.number().int().min(50).max(120).default(85),
  existing_retirement_corpus: z.coerce.number().min(0).default(0),
})

const childEducationSchema = z.object({
  child_name: z.string().min(1),
  child_dob: z.string().optional(),
  education_type: z.enum(['school', 'undergraduate', 'postgraduate', 'abroad']).optional(),
  target_year: z.coerce.number().int().optional(),
  estimated_cost_today: z.coerce.number().min(0).optional(),
  education_inflation: z.coerce.number().min(0).max(25).default(10),
})

const homePurchaseSchema = z.object({
  target_property_value: z.coerce.number().min(0).optional(),
  down_payment_pct: z.coerce.number().min(0).max(100).default(20),
  property_inflation: z.coerce.number().min(0).max(25).default(8),
  target_location: z.string().optional(),
})

const vehiclePurchaseSchema = z.object({
  vehicle_type: z.enum(['two_wheeler', 'car', 'commercial']).optional(),
  target_vehicle: z.string().optional(),
  expected_price: z.coerce.number().min(0).optional(),
  down_payment_pct: z.coerce.number().min(0).max(100).default(20),
  price_inflation: z.coerce.number().min(0).max(20).default(5),
})

const weddingSchema = z.object({
  for_whom: z.string().optional(),
  estimated_guests: z.coerce.number().int().min(0).optional(),
  estimated_cost_today: z.coerce.number().min(0).optional(),
  cost_inflation: z.coerce.number().min(0).max(25).default(8),
})

const vacationSchema = z.object({
  destination: z.string().optional(),
  travel_month: z.string().optional(),
  travelers_count: z.coerce.number().int().min(1).default(1),
  estimated_cost: z.coerce.number().min(0).optional(),
})

const debtFreedomSchema = z.object({
  strategy: z.enum(['avalanche', 'snowball']).default('avalanche'),
  extra_monthly_payment: z.coerce.number().min(0).default(0),
})

const emptySchema = z.object({})

export const goalMetadataSchemas: Record<GoalType, z.ZodType> = {
  emergency_fund: emergencyFundSchema,
  retirement: retirementSchema,
  child_education: childEducationSchema,
  home_purchase: homePurchaseSchema,
  vehicle_purchase: vehiclePurchaseSchema,
  wedding: weddingSchema,
  vacation: vacationSchema,
  debt_freedom: debtFreedomSchema,
  custom: emptySchema,
}
