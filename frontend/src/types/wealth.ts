import type { UUID } from './common.ts'

export interface NetWorthSnapshot {
  id: UUID
  date: string
  total_assets: string
  total_liabilities: string
  net_worth: string
  asset_breakdown: Record<string, string>
  liability_breakdown: Record<string, string>
}

export interface CurrentNetWorth {
  total_assets: string
  total_liabilities: string
  net_worth: string
  accounts: { id: string; name: string; balance: string; type: string }[]
  investments: { id: string; name: string; current_value: string; type: string }[]
  liabilities: { id: string; name: string; current_balance: string; type: string }[]
}

export interface HealthScore {
  overall_score: number
  components: {
    net_worth_score: number
    debt_ratio_score: number
    savings_rate_score: number
    emergency_fund_score: number
  }
  recommendations: string[]
}

export interface Recommendation {
  type: string
  title: string
  description: string
  priority: 'high' | 'medium' | 'low'
}
