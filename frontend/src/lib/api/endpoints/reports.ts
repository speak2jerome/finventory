import apiClient from '../client.ts'

interface ReportParams {
  start_date?: string
  end_date?: string
  period?: string
}

export const reportsApi = {
  incomeVsExpense: (params?: ReportParams) =>
    apiClient.get('/reports/income-vs-expense/', { params }).then((r) => r.data),

  spendingByCategory: (params?: ReportParams) =>
    apiClient.get('/reports/spending-by-category/', { params }).then((r) => r.data),

  incomeByCategory: (params?: ReportParams) =>
    apiClient.get('/reports/income-by-category/', { params }).then((r) => r.data),

  cashFlow: (params?: ReportParams) =>
    apiClient.get('/reports/cash-flow/', { params }).then((r) => r.data),

  cashflowDiagram: (params: { start_date: string; end_date: string }) =>
    apiClient.get('/reports/cashflow-diagram/', { params }).then((r) => r.data),

  calendarEvents: (params: { start_date: string; end_date: string }) =>
    apiClient.get('/reports/calendar-events/', { params }).then((r) => r.data),
}
