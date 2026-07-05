import { useQuery } from '@tanstack/react-query'
import { queryKeys } from '@/lib/queryKeys.ts'
import { transactionsApi } from '@/lib/api/endpoints/transactions.ts'
import { accountsApi } from '@/lib/api/endpoints/accounts.ts'
import { recurringApi } from '@/lib/api/endpoints/recurring.ts'
import { wealthApi } from '@/lib/api/endpoints/wealth.ts'

export function useTransactionSummary() {
  return useQuery({
    queryKey: queryKeys.transactions.summary(),
    queryFn: () => transactionsApi.summary(),
  })
}

export function useAccounts() {
  return useQuery({
    queryKey: queryKeys.accounts.lists(),
    queryFn: () => accountsApi.list({ page_size: 100 }),
  })
}

export function useUpcomingInstances() {
  return useQuery({
    queryKey: queryKeys.recurring.instances.upcoming(),
    queryFn: () => recurringApi.upcomingInstances(),
  })
}

export function useNetWorth() {
  return useQuery({
    queryKey: queryKeys.wealth.netWorth(),
    queryFn: () => wealthApi.getNetWorth(),
  })
}

export function useNetWorthHistory() {
  return useQuery({
    queryKey: queryKeys.wealth.history(),
    queryFn: () => wealthApi.getHistory(),
  })
}

export function useHealthScore() {
  return useQuery({
    queryKey: queryKeys.wealth.healthScore(),
    queryFn: () => wealthApi.getHealthScore(),
  })
}
