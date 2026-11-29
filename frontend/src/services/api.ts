import type { AuthResponse } from '../types/auth'
import type {
  Appointment,
  AppointmentStatus,
  BusinessProfile,
  Customer,
  FAQ,
  ReceptionistSettings,
} from '../types/business'
import type { VoiceAudioTurn, VoiceSession, VoiceSessionHistoryItem, VoiceTurn } from '../types/voice'

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL ?? 'http://localhost:8000'
let accessToken: string | null = null
let refreshInFlight: Promise<AuthResponse | null> | null = null

export class ApiError extends Error {
  status: number

  constructor(status: number, message: string) {
    super(message)
    this.name = 'ApiError'
    this.status = status
  }
}

export function getApiBaseUrl(
  configuredUrl = API_BASE_URL,
  production = import.meta.env.PROD,
): string {
  let parsedUrl: URL
  try {
    parsedUrl = new URL(configuredUrl)
  } catch {
    throw new ApiError(0, 'The API URL is invalid.')
  }
  if (
    !['http:', 'https:'].includes(parsedUrl.protocol)
    || !parsedUrl.host
    || parsedUrl.username
    || parsedUrl.password
    || parsedUrl.search
    || parsedUrl.hash
  ) {
    throw new ApiError(0, 'The API URL is invalid.')
  }
  if (production && parsedUrl.protocol !== 'https:') {
    throw new ApiError(0, 'The API URL must use HTTPS in production.')
  }
  return configuredUrl.replace(/\/+$/, '')
}

export function setAccessToken(token: string | null) {
  accessToken = token
}

async function readError(response: Response): Promise<ApiError> {
  let message = 'Something went wrong. Please try again.'
  try {
    const body = (await response.json()) as { detail?: unknown }
    if (typeof body.detail === 'string') {
      message = body.detail
    } else if (Array.isArray(body.detail)) {
      const details = body.detail
        .map((item: unknown) => {
          if (!item || typeof item !== 'object' || !('msg' in item)) return null
          const location = 'loc' in item && Array.isArray(item.loc) ? item.loc.join('.') : ''
          const description = typeof item.msg === 'string' ? item.msg : ''
          return description ? `${location ? `${location}: ` : ''}${description}` : null
        })
        .filter((item): item is string => item !== null)
      if (details.length) message = details.join('; ')
    }
  } catch {
    message = response.statusText || message
  }
  return new ApiError(response.status, message)
}

async function refreshSession(): Promise<AuthResponse | null> {
  if (!refreshInFlight) {
    refreshInFlight = fetch(`${getApiBaseUrl()}/api/v1/auth/refresh`, {
      method: 'POST',
      credentials: 'include',
    })
      .then(async (response) => {
        if (response.status === 401) return null
        if (!response.ok) throw await readError(response)
        return (await response.json()) as AuthResponse
      })
      .finally(() => {
        refreshInFlight = null
      })
  }
  return refreshInFlight
}

export async function restoreSession(): Promise<AuthResponse | null> {
  const result = await refreshSession()
  setAccessToken(result?.access_token ?? null)
  return result
}

async function request<T>(
  path: string,
  init: RequestInit = {},
  retry = true,
): Promise<T> {
  const headers = new Headers(init.headers)
  if (init.body && !headers.has('Content-Type')) headers.set('Content-Type', 'application/json')
  if (accessToken) headers.set('Authorization', `Bearer ${accessToken}`)

  const response = await fetch(`${getApiBaseUrl()}${path}`, {
    ...init,
    headers,
    credentials: 'include',
  })

  if (response.status === 401 && retry && !path.includes('/auth/')) {
    const refreshed = await refreshSession()
    if (refreshed) {
      setAccessToken(refreshed.access_token)
      return request<T>(path, init, false)
    }
  }
  if (!response.ok) throw await readError(response)
  if (response.status === 204) return undefined as T
  return (await response.json()) as T
}

export const authApi = {
  register: (values: {
    full_name: string
    email: string
    password: string
    business_name: string
    industry: string
  }) =>
    request<AuthResponse>('/api/v1/auth/register', {
      method: 'POST',
      body: JSON.stringify(values),
    }),
  login: (values: { email: string; password: string }) =>
    request<AuthResponse>('/api/v1/auth/login', {
      method: 'POST',
      body: JSON.stringify(values),
    }),
  logout: () =>
    request<{ message: string }>('/api/v1/auth/logout', { method: 'POST' }),
  me: () => request<AuthResponse['user']>('/api/v1/auth/me'),
  forgotPassword: (email: string) =>
    request<{ message: string }>('/api/v1/auth/forgot-password', {
      method: 'POST',
      body: JSON.stringify({ email }),
    }),
  resetPassword: (token: string, new_password: string) =>
    request<{ message: string }>('/api/v1/auth/reset-password', {
      method: 'POST',
      body: JSON.stringify({ token, new_password }),
    }),
}

export const businessApi = {
  getUsage: () => request<{
    plan: 'free' | 'starter' | 'professional' | 'business'
    period_start: string; period_end: string
    usage: Record<'ai_requests' | 'receptionist_sessions' | 'tokens' | 'audio_seconds' | 'stt_seconds' | 'tts_seconds', number>
    limits: Record<'ai_requests' | 'receptionist_sessions' | 'tokens' | 'audio_seconds' | 'stt_seconds' | 'tts_seconds', number>
    remaining: Record<'ai_requests' | 'receptionist_sessions' | 'tokens' | 'audio_seconds' | 'stt_seconds' | 'tts_seconds', number>
  }>('/api/v1/usage/current'),
  getUsageHistory: () => request<Array<{
    id: string; provider: string; operation: string; input_units: number; output_units: number; created_at: string
  }>>('/api/v1/usage/history'),
  listHandoffs: (status = '') =>
    request<Array<{
      id: string; session_id: string | null; customer_id: string | null; assigned_staff_id: string | null
      status: 'pending' | 'assigned' | 'in_progress' | 'resolved' | 'rejected' | 'closed'
      priority: 'low' | 'normal' | 'high' | 'urgent'; subject: string; reason: string
      created_at: string; updated_at: string; customer_name: string | null
      customer_phone: string | null; customer_email: string | null
      assigned_staff_name: string | null; context_messages: Array<{ role: string; content: string; created_at: string }>
    }>>(`/api/v1/handoffs${status ? `?status=${encodeURIComponent(status)}` : ''}`),
  createStaff: (values: { name: string; email: string; role: string }) =>
    request<{ id: string; name: string; email: string; role: string; is_active: boolean }>('/api/v1/handoffs/staff', {
      method: 'POST', body: JSON.stringify(values),
    }),
  listHandoffStaff: () =>
    request<Array<{ id: string; name: string; email: string; role: string; is_active: boolean }>>('/api/v1/handoffs/staff'),
  updateHandoff: (id: string, values: {
    status?: 'pending' | 'assigned' | 'in_progress' | 'resolved' | 'rejected' | 'closed'
    priority?: 'low' | 'normal' | 'high' | 'urgent'
    assigned_staff_id?: string | null
  }) => request<unknown>(`/api/v1/handoffs/${id}`, { method: 'PATCH', body: JSON.stringify(values) }),
  listHandoffHistory: (id: string) =>
    request<Array<{ id: string; event_type: string; actor_user_id: string | null; details: Record<string, unknown>; created_at: string }>>(`/api/v1/handoffs/${id}/history`),
  listHandoffNotifications: () =>
    request<Array<{ id: string; handoff_request_id: string | null; title: string; body: string; read_at: string | null; created_at: string }>>('/api/v1/handoffs/notifications'),
  markHandoffNotificationRead: (id: string) =>
    request<unknown>(`/api/v1/handoffs/notifications/${id}/read`, { method: 'PATCH' }),
  getAnalyticsSummary: () => request<{
    total_customers: number
    total_appointments: number
    upcoming_appointments: number
    completed_appointments: number
    cancelled_appointments: number
    receptionist_sessions: number
    human_handoffs: number
    unresolved_handoffs: number
    usage_input_units: number
    usage_output_units: number
  }>('/api/v1/analytics/summary'),
  getProfile: () => request<BusinessProfile>('/api/v1/business'),
  updateProfile: (values: Partial<Omit<BusinessProfile, 'id'>>) =>
    request<BusinessProfile>('/api/v1/business', { method: 'PUT', body: JSON.stringify(values) }),
  getReceptionist: () => request<ReceptionistSettings>('/api/v1/receptionist'),
  updateReceptionist: (values: Partial<Omit<ReceptionistSettings, 'id'>>) =>
    request<ReceptionistSettings>('/api/v1/receptionist', { method: 'PUT', body: JSON.stringify(values) }),
  listCustomers: (q = '', options: { limit?: number; offset?: number; has_email?: boolean | null; has_phone?: boolean | null } = {}) => {
    const params = new URLSearchParams()
    if (q) params.set('q', q)
    if (options.limit !== undefined) params.set('limit', String(options.limit))
    if (options.offset !== undefined) params.set('offset', String(options.offset))
    if (options.has_email !== null && options.has_email !== undefined) params.set('has_email', String(options.has_email))
    if (options.has_phone !== null && options.has_phone !== undefined) params.set('has_phone', String(options.has_phone))
    const suffix = params.toString()
    return request<Customer[]>(`/api/v1/customers${suffix ? `?${suffix}` : ''}`)
  },
  createCustomer: (values: { name: string; phone: string | null; email: string | null; notes: string | null }) =>
    request<Customer>('/api/v1/customers', { method: 'POST', body: JSON.stringify(values) }),
  updateCustomer: (id: string, values: { name: string; phone: string | null; email: string | null; notes: string | null }) =>
    request<Customer>(`/api/v1/customers/${id}`, { method: 'PUT', body: JSON.stringify(values) }),
  deleteCustomer: (id: string) => request<void>(`/api/v1/customers/${id}`, { method: 'DELETE' }),
  listAppointments: (query: {
    q?: string
    status?: AppointmentStatus | ''
    limit?: number
    offset?: number
    starts_after?: string
    starts_before?: string
  } = {}) => {
    const params = new URLSearchParams()
    if (query.q) params.set('q', query.q)
    if (query.status) params.set('status', query.status)
    if (query.limit !== undefined) params.set('limit', String(query.limit))
    if (query.offset !== undefined) params.set('offset', String(query.offset))
    if (query.starts_after) params.set('starts_after', query.starts_after)
    if (query.starts_before) params.set('starts_before', query.starts_before)
    const suffix = params.toString()
    return request<Appointment[]>(`/api/v1/appointments${suffix ? `?${suffix}` : ''}`)
  },
  createAppointment: (values: {
    customer_id: string
    service: string
    starts_at: string
    ends_at: string
    status: AppointmentStatus
    notes: string | null
  }) => request<Appointment>('/api/v1/appointments', { method: 'POST', body: JSON.stringify(values) }),
  updateAppointment: (id: string, values: {
    customer_id: string
    service: string
    starts_at: string
    ends_at: string
    status: AppointmentStatus
    notes: string | null
  }) => request<Appointment>(`/api/v1/appointments/${id}`, { method: 'PUT', body: JSON.stringify(values) }),
  cancelAppointment: (id: string, values: { customer_id: string; customer_phone: string; confirmation: true; idempotency_key: string }) =>
    request<Appointment>(`/api/v1/appointments/${id}/cancel`, { method: 'POST', body: JSON.stringify(values) }),
  rescheduleAppointment: (id: string, values: {
    customer_id: string
    customer_phone: string
    confirmation: true
    idempotency_key: string
    starts_at: string
    ends_at: string
  }) => request<Appointment>(`/api/v1/appointments/${id}/reschedule`, { method: 'POST', body: JSON.stringify(values) }),
  listAppointmentAudit: (id: string) =>
    request<Array<{ id: string; action: string; details: Record<string, string>; created_at: string }>>(`/api/v1/appointments/${id}/audit`),
  deleteAppointment: (id: string) => request<void>(`/api/v1/appointments/${id}`, { method: 'DELETE' }),
  listFaqs: (q = '') =>
    request<FAQ[]>(`/api/v1/knowledge/faqs${q ? `?q=${encodeURIComponent(q)}` : ''}`),
  createFaq: (values: { question: string; answer: string }) =>
    request<FAQ>('/api/v1/knowledge/faqs', { method: 'POST', body: JSON.stringify(values) }),
  updateFaq: (id: string, values: { question: string; answer: string }) =>
    request<FAQ>(`/api/v1/knowledge/faqs/${id}`, { method: 'PUT', body: JSON.stringify(values) }),
  deleteFaq: (id: string) => request<void>(`/api/v1/knowledge/faqs/${id}`, { method: 'DELETE' }),
}

export const voiceApi = {
  startSession: () => request<VoiceSession>('/api/v1/voice/sessions', { method: 'POST' }),
  resumeSession: (id: string) =>
    request<VoiceSession>(`/api/v1/voice/sessions/${id}/start`, { method: 'POST' }),
  sendMessage: (id: string, content: string) =>
    request<VoiceTurn>(`/api/v1/voice/sessions/${id}/messages`, {
      method: 'POST',
      body: JSON.stringify({ content }),
    }),
  sendAudio: (id: string, audio: Blob) => {
    const form = new FormData()
    form.append('audio', audio, 'voice.webm')
    return request<VoiceAudioTurn>(`/api/v1/voice/sessions/${id}/audio`, {
      method: 'POST',
      body: form,
    })
  },
  endSession: (id: string) =>
    request<VoiceSession>(`/api/v1/voice/sessions/${id}/end`, { method: 'POST' }),
  listSessions: (limit = 30) =>
    request<VoiceSessionHistoryItem[]>(`/api/v1/voice/sessions?limit=${limit}`),
  getSession: (id: string) => request<VoiceSession>(`/api/v1/voice/sessions/${id}`),
}
