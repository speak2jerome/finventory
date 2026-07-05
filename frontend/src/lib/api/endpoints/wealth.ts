import apiClient from '../client.ts'
import type { CurrentNetWorth, NetWorthSnapshot, HealthScore, Recommendation } from '@/types/wealth.ts'

export const wealthApi = {
  getNetWorth: () =>
    apiClient.get<CurrentNetWorth>('/wealth/net-worth/').then((r) => r.data),

  getHistory: (params?: Record<string, unknown>) =>
    apiClient.get<NetWorthSnapshot[]>('/wealth/net-worth/history/', { params }).then((r) => r.data),

  getRecommendations: () =>
    apiClient.get<Recommendation[]>('/wealth/recommendations/').then((r) => r.data),

  getHealthScore: () =>
    apiClient.get<HealthScore>('/wealth/health-score/').then((r) => r.data),
}
