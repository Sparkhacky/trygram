import axios from 'axios'

export const api = axios.create({
  baseURL: '/api/v1',
  headers: { 'Content-Type': 'application/json' },
})

// ---------------------------------------------------------------------------
// Types matching backend schemas
// ---------------------------------------------------------------------------

export interface Channel {
  id: number
  telegram_id: number
  username: string | null
  title: string
  description: string | null
  channel_type: string
  member_count: number | null
  is_verified: boolean
  is_scam: boolean
  scrape_status: string
  last_scraped_at: string | null
  scrape_interval_minutes: number
  created_at: string
}

export interface Message {
  id: number
  message_id: number
  channel_id: number
  sender_id: number | null
  sender_username: string | null
  text: string | null
  views: number
  forwards: number
  replies: number
  has_media: boolean
  media_type: string | null
  is_forwarded: boolean
  links: string[]
  hashtags: string[]
  mentions: string[]
  message_date: string
  scraped_at: string
}

export interface User {
  id: number
  telegram_id: number
  username: string | null
  first_name: string | null
  last_name: string | null
  is_bot: boolean
  is_verified: boolean
  is_scam: boolean
  breach_count: number
  risk_score: number
  tags: unknown[]
  first_seen_at: string
  last_seen_at: string
}

export interface IOC {
  id: number
  message_id: number
  ioc_type: string
  value: string
  vt_score: string | null
  is_malicious: boolean | null
  threat_names: string[]
  first_seen_at: string
}

export interface Alert {
  id: number
  channel_id: number
  name: string
  keywords: string[]
  regex_pattern: string | null
  is_active: boolean
  match_count: number
  last_triggered_at: string | null
  created_at: string
}

export interface DashboardStats {
  total_channels: number
  active_channels: number
  total_messages: number
  total_users: number
  total_iocs: number
  malicious_iocs: number
  recent_jobs: ScrapeJob[]
}

export interface ScrapeJob {
  id: number
  channel_id: number
  started_at: string
  finished_at: string | null
  messages_scraped: number
  iocs_found: number
  status: string
  error_message: string | null
}

export interface SearchResponse {
  total: number
  results: Message[]
}

// ---------------------------------------------------------------------------
// API helpers
// ---------------------------------------------------------------------------

export const channelsApi = {
  list: (skip = 0, limit = 50) =>
    api.get<Channel[]>('/channels', { params: { skip, limit } }).then(r => r.data),
  get: (id: number) => api.get<Channel>(`/channels/${id}`).then(r => r.data),
  add: (identifier: string, interval = 60) =>
    api.post<Channel>('/channels', { identifier, scrape_interval_minutes: interval }).then(r => r.data),
  delete: (id: number) => api.delete(`/channels/${id}`),
  scrape: (id: number) => api.post(`/channels/${id}/scrape`),
  stats: (id: number) => api.get(`/channels/${id}/stats`).then(r => r.data),
  jobs: (id: number) => api.get<ScrapeJob[]>(`/channels/${id}/jobs`).then(r => r.data),
}

export const messagesApi = {
  list: (channelId?: number, skip = 0, limit = 50) =>
    api
      .get<Message[]>('/messages', { params: { channel_id: channelId, skip, limit } })
      .then(r => r.data),
  search: (q: string, channelIds?: number[], limit = 50, offset = 0) =>
    api
      .get<SearchResponse>('/messages/search', {
        params: {
          q,
          channel_ids: channelIds?.join(','),
          limit,
          offset,
        },
      })
      .then(r => r.data),
}

export const usersApi = {
  list: (skip = 0, limit = 50) =>
    api.get<User[]>('/users', { params: { skip, limit } }).then(r => r.data),
}

export const iocsApi = {
  list: (params?: { ioc_type?: string; is_malicious?: boolean; limit?: number }) =>
    api.get<IOC[]>('/iocs', { params }).then(r => r.data),
  enrich: (id: number) => api.post<IOC>(`/iocs/${id}/enrich`).then(r => r.data),
  enrichAll: () => api.post('/iocs/enrich-all'),
}

export const alertsApi = {
  list: () => api.get<Alert[]>('/alerts').then(r => r.data),
  create: (data: { channel_id: number; name: string; keywords: string[]; regex_pattern?: string; notify_webhook?: string }) =>
    api.post<Alert>('/alerts', data).then(r => r.data),
  delete: (id: number) => api.delete(`/alerts/${id}`),
  toggle: (id: number) => api.patch<Alert>(`/alerts/${id}/toggle`).then(r => r.data),
}

export const statsApi = {
  dashboard: () => api.get<DashboardStats>('/stats').then(r => r.data),
}
