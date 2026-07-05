import apiClient from '../client.ts'
import type { PaginatedResponse } from '@/types/common.ts'
import type { Notification, UnreadCount } from '@/types/notification.ts'

export const notificationsApi = {
  list: (params?: Record<string, unknown>) =>
    apiClient.get<PaginatedResponse<Notification>>('/notifications/', { params }).then((r) => r.data),

  unreadCount: () =>
    apiClient.get<UnreadCount>('/notifications/unread-count/').then((r) => r.data),

  markAsRead: (id: string) =>
    apiClient.post(`/notifications/${id}/read/`).then((r) => r.data),

  markAllRead: () =>
    apiClient.post('/notifications/mark-all-read/').then((r) => r.data),
}
