import apiClient from '../client.ts'

export const calculatorsApi = {
  fdMaturity: (data: Record<string, unknown>) =>
    apiClient.post('/calculators/fd-maturity/', data).then((r) => r.data),

  sipProjection: (data: Record<string, unknown>) =>
    apiClient.post('/calculators/sip-projection/', data).then((r) => r.data),

  rdMaturity: (data: Record<string, unknown>) =>
    apiClient.post('/calculators/rd-maturity/', data).then((r) => r.data),

  ppfProjection: (data: Record<string, unknown>) =>
    apiClient.post('/calculators/ppf-projection/', data).then((r) => r.data),

  bondYtm: (data: Record<string, unknown>) =>
    apiClient.post('/calculators/bond-ytm/', data).then((r) => r.data),

  amortization: (data: Record<string, unknown>) =>
    apiClient.post('/calculators/amortization/', data).then((r) => r.data),

  prepaymentImpact: (data: Record<string, unknown>) =>
    apiClient.post('/calculators/prepayment-impact/', data).then((r) => r.data),

  ccPayoff: (data: Record<string, unknown>) =>
    apiClient.post('/calculators/cc-payoff/', data).then((r) => r.data),

  retirementCorpus: (data: Record<string, unknown>) =>
    apiClient.post('/calculators/retirement-corpus/', data).then((r) => r.data),

  futureCost: (data: Record<string, unknown>) =>
    apiClient.post('/calculators/future-cost/', data).then((r) => r.data),

  monthlySavings: (data: Record<string, unknown>) =>
    apiClient.post('/calculators/monthly-savings/', data).then((r) => r.data),

  incomeTax: (data: Record<string, unknown>) =>
    apiClient.post('/calculators/income-tax/', data).then((r) => r.data),

  regimeComparison: (data: Record<string, unknown>) =>
    apiClient.post('/tax/regime-comparison/', data).then((r) => r.data),
}
