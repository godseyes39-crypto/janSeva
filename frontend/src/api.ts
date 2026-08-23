import type {
  AnalyticsOverview,
  Grievance,
  GrievanceDetail,
  Hotspot,
  Named,
  Notification,
  TokenResponse,
  User,
} from './types'

const BASE = '/api/v1'
const TOKEN_KEY = 'janseva.tokens'

interface StoredTokens {
  access_token: string
  refresh_token: string
}

export function loadTokens(): StoredTokens | null {
  const raw = localStorage.getItem(TOKEN_KEY)
  return raw ? (JSON.parse(raw) as StoredTokens) : null
}

export function saveTokens(tokens: StoredTokens): void {
  localStorage.setItem(TOKEN_KEY, JSON.stringify(tokens))
}

export function clearTokens(): void {
  localStorage.removeItem(TOKEN_KEY)
}

export class ApiError extends Error {
  status: number
  constructor(status: number, message: string) {
    super(message)
    this.status = status
  }
}

async function request<T>(path: string, init: RequestInit = {}, retry = true): Promise<T> {
  const tokens = loadTokens()
  const headers = new Headers(init.headers)
  if (tokens) headers.set('Authorization', `Bearer ${tokens.access_token}`)
  if (init.body && !(init.body instanceof FormData)) {
    headers.set('Content-Type', 'application/json')
  }

  const response = await fetch(`${BASE}${path}`, { ...init, headers })

  if (response.status === 401 && retry && tokens?.refresh_token) {
    const refreshed = await fetch(`${BASE}/auth/refresh`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ refresh_token: tokens.refresh_token }),
    })
    if (refreshed.ok) {
      saveTokens((await refreshed.json()) as TokenResponse)
      return request<T>(path, init, false)
    }
    clearTokens()
  }

  if (!response.ok) {
    let message = response.statusText
    try {
      const body = await response.json()
      if (typeof body.detail === 'string') message = body.detail
    } catch {
      // response had no JSON body
    }
    throw new ApiError(response.status, message)
  }

  if (response.status === 204) return undefined as T
  return (await response.json()) as T
}

const json = (body: unknown): RequestInit => ({ method: 'POST', body: JSON.stringify(body) })

export const api = {
  login: (identifier: string, password: string) =>
    request<TokenResponse>('/auth/login', json({ identifier, password })),
  register: (payload: Record<string, string>) =>
    request<TokenResponse>('/auth/register', json(payload)),
  sendOtp: (mobile: string) => request<{ demo_otp: string }>('/auth/send-otp', json({ mobile })),
  verifyOtp: (mobile: string, otp: string) =>
    request<TokenResponse>('/auth/verify-otp', json({ mobile, otp })),
  me: () => request<User>('/auth/me'),

  createGrievance: (payload: {
    text: string
    language?: string | null
    address_text?: string | null
    latitude?: number | null
    longitude?: number | null
  }) => request<Grievance>('/grievances', json(payload)),
  uploadAttachment: (grievanceId: string, file: File) => {
    const form = new FormData()
    form.append('file', file)
    return request<Grievance>(`/grievances/${grievanceId}/attachments`, {
      method: 'POST',
      body: form,
    })
  },
  myGrievances: () => request<Grievance[]>('/citizens/grievances'),
  grievance: (id: string) => request<GrievanceDetail>(`/grievances/${id}`),
  grievanceByNumber: (num: string) => request<GrievanceDetail>(`/grievances/by-number/${num}`),
  feedback: (id: string, rating: number, comment: string, resolved: boolean) =>
    request<unknown>(`/grievances/${id}/feedback`, json({ rating, comment, resolved_successfully: resolved })),
  reopen: (id: string, reason: string) => request<Grievance>(`/grievances/${id}/reopen`, json({ reason })),
  analyze: (text: string) => request<Record<string, unknown>>('/ai/analyze', json({ text })),

  officerGrievances: (params: Record<string, string>) =>
    request<Grievance[]>(`/officer/grievances?${new URLSearchParams(params).toString()}`),
  updateStatus: (id: string, status: string, remarks: string) =>
    request<Grievance>(`/officer/grievances/${id}/status`, {
      method: 'PUT',
      body: JSON.stringify({ status, remarks }),
    }),
  acceptGrievance: (id: string) => request<Grievance>(`/officer/grievances/${id}/accept`, { method: 'POST' }),
  reassign: (id: string, payload: { department_id?: string; officer_id?: string; reason: string }) =>
    request<Grievance>(`/officer/grievances/${id}/reassign`, {
      method: 'PUT',
      body: JSON.stringify(payload),
    }),

  departments: () => request<Named[]>('/admin/departments'),
  categories: () => request<Named[]>('/admin/categories'),
  wards: () => request<Named[]>('/admin/wards'),
  runSlaSweep: () => request<{ escalated: number }>('/admin/sla/run-sweep', { method: 'POST' }),
  slaRules: () => request<Array<{ id: string; priority: string; resolution_hours: number; escalation_hours: number | null; category_id: string | null; is_active: boolean }>>('/admin/sla-rules'),

  overview: () => request<AnalyticsOverview>('/analytics/overview'),
  hotspots: () => request<Hotspot[]>('/analytics/hotspots'),
  satisfaction: () => request<Record<string, number | null>>('/analytics/satisfaction'),

  notifications: () => request<Notification[]>('/notifications'),
  markAllRead: () => request<{ updated: number }>('/notifications/read-all', { method: 'PUT' }),
}
