// Devoirs IA - API Service
// Client Axios configuré avec interceptors

import axios, { AxiosError, InternalAxiosRequestConfig } from 'axios'
import { getAuthTokens, setAuthTokens, clearAuthTokens } from '../hooks/useAuthStorage'
import type { ChildWithStats } from '../types'

// Types des variables d'environnement déclarés dans src/vite-env.d.ts
const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000/api/v1'

// Types pour les réponses API
interface ApiErrorResponse {
  detail:
    | string
    | { type: string; loc: unknown[]; msg: string; input: unknown }[]
}

// Types pour les données enfant
interface ChildCreateData {
  first_name: string
  age?: number
  school_level?: string
  avatar?: string
  preferred_subjects?: string[]
  difficulty_preference?: string
  enable_recitation?: boolean
  enable_tts?: boolean
}

interface ChildUpdateData {
  first_name?: string
  age?: number
  school_level?: string
  avatar?: string
  preferred_subjects?: string[]
  difficulty_preference?: string
  enable_recitation?: boolean
  enable_tts?: boolean
}

interface SessionCreateData {
  child_id: string
  subject: string
  topic?: string
}

interface SessionUpdateData {
  child_id?: string
  subject?: string
  topic?: string
  status?: string
  total_interactions?: number
  correct_answers?: number
  hints_given?: number
  recitations_completed?: number
  parent_summary?: string
  skills_worked?: string[]
  difficulties_noted?: string[]
  started_at?: string
  ended_at?: string
  duration_seconds?: number
}

interface AlertUpdateData {
  status?: string
  resolution_note?: string
}

interface DashboardOverviewResponse {
  total_children: number
  total_sessions: number
  total_sessions_today: number
  total_sessions_week: number
  total_sessions_month: number
  total_interactions: number
  alerts_unread: number
}

interface ChildProgressResponse {
  child_id: string
  first_name: string
  total_sessions: number
  total_interactions: number
  current_streak: number
}

interface SubjectProgressItem {
  subject: string
  progress: number
}

export const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
  timeout: 30000,
})

// Request interceptor - add auth token
api.interceptors.request.use(
  (config: InternalAxiosRequestConfig) => {
    const tokens = getAuthTokens()
    if (tokens?.access_token) {
      config.headers.Authorization = `Bearer ${tokens.access_token}`
    }
    return config
  },
  (error: unknown) => Promise.reject(error),
)

// Response interceptor - handle token refresh
api.interceptors.response.use(
  (response) => response,
  async (error: AxiosError) => {
    const originalRequest = error.config as InternalAxiosRequestConfig & { _retry?: boolean }

    // Un 401 sur les endpoints d'authentification signifie « identifiants
    // invalides », PAS « session expirée » : ne pas déclencher refresh+retry.
    // Sinon, un login échoué rafraîchit silencieusement les tokens stockés —
    // et l'utilisateur se retrouve « connecté » (session fantôme) au
    // chargement suivant sans avoir fourni de bon mot de passe.
    // Bug signalé en UAT Phase 2 (gap G-2-1, 2026-12-28).
    const requestUrl = originalRequest.url ?? ''
    const isAuthEndpoint =
      requestUrl.includes('/auth/login') ||
      requestUrl.includes('/auth/register') ||
      requestUrl.includes('/auth/refresh')

    if (
      error.response?.status === 401 &&
      !originalRequest._retry &&
      !isAuthEndpoint
    ) {
      originalRequest._retry = true

      try {
        const tokens = getAuthTokens()
        if (tokens?.refresh_token) {
          const response = await axios.post<{ access_token: string; refresh_token: string }>(
            `${API_BASE_URL}/auth/refresh`,
            { refresh_token: tokens.refresh_token },
          )

          const { access_token, refresh_token } = response.data
          setAuthTokens({ access_token, refresh_token })

          originalRequest.headers.Authorization = `Bearer ${access_token}`
          return api(originalRequest)
        }
      } catch {
        // Refresh failed - logout (no secrets leaked in log)
        clearAuthTokens()
        window.location.href = '/login'
      }
    }

    return Promise.reject(error)
  },
)

// Helper to extract error message safely without leaking internal structure
function extractErrorMessage(error: unknown): string {
  if (error instanceof AxiosError) {
    const detail = error.response?.data as ApiErrorResponse | undefined
    if (!detail) return error.message || 'Erreur de requête'

    if (typeof detail.detail === 'string') {
      return detail.detail
    }
    if (Array.isArray(detail.detail)) {
      return detail.detail
        .map((e) => (typeof e === 'object' && e !== null && 'msg' in e && typeof e.msg === 'string' ? e.msg : 'Erreur de validation'))
        .join(', ')
    }
    if (
      detail.detail &&
      typeof detail.detail === 'object' &&
      'msg' in detail.detail &&
      typeof (detail.detail as { msg: unknown }).msg === 'string'
    ) {
      return (detail.detail as { msg: string }).msg
    }
    return 'Erreur de requête'
  }
  if (error instanceof Error) {
    return error.message
  }
  return 'Erreur inconnue'
}

export { extractErrorMessage }

// API endpoints
export const authApi = {
  login: (email: string, password: string) =>
    api.post<{ access_token: string; refresh_token: string }>('/auth/login', { email, password }),
  register: (data: { email: string; password: string; full_name?: string }) =>
    api.post<{ id: string; email: string }>('/auth/register', data),
  refresh: (refresh_token: string) =>
    api.post<{ access_token: string; refresh_token: string }>('/auth/refresh', { refresh_token }),
  me: () =>
    api.get<{
      id: string
      email: string
      full_name: string | null
      is_active: boolean
      is_verified: boolean
      must_change_password: boolean
      created_at: string
    }>('/auth/me'),
  changePassword: (data: {
    current_password: string
    new_password: string
    confirm_password: string
  }) => api.post('/auth/change-password', data),
}

export const childrenApi = {
  list: () => api.get<ChildWithStats[]>('/children'),
  create: (data: ChildCreateData) => api.post<ChildWithStats>('/children', data),
  get: (id: string) => api.get<ChildWithStats>(`/children/${id}`),
  update: (id: string, data: ChildUpdateData) => api.patch<ChildWithStats>(`/children/${id}`, data),
  delete: (id: string) => api.delete<void>(`/children/${id}`),
}

export const sessionsApi = {
  list: (params?: {
    child_id?: string
    subject?: string
    status?: string
    limit?: number
    offset?: number
  }) => api.get('/sessions', { params }),
  create: (data: SessionCreateData) => api.post('/sessions', data),
  get: (id: string) => api.get(`/sessions/${id}`),
  getFull: (id: string) => api.get(`/sessions/${id}/full`),
  update: (id: string, data: SessionUpdateData) => api.patch(`/sessions/${id}`, data),
  end: (id: string, generate_summary = true) =>
    api.post(`/sessions/${id}/end`, { generate_summary }),
}

// Timeout dédié aux endpoints LLM : un modèle de raisonnement peut mettre
// 30-60 s à répondre — le timeout global de 30 s coupait la requête côté
// enfant alors que le backend terminait quand même la réponse (bug UAT
// G-2-3 : ECONNABORTED + bulle « Oups » alors que l'IA avait répondu).
const LLM_REQUEST_TIMEOUT_MS = 120000

export const interactionsApi = {
  list: (sessionId: string, params?: { limit?: number; offset?: number }) =>
    api.get(`/interactions/session/${sessionId}`, { params }),
  text: (data: { session_id: string; message: string }) =>
    api.post('/interactions/text', data, { timeout: LLM_REQUEST_TIMEOUT_MS }),
  image: (sessionId: string, file: File) => {
    const formData = new FormData()
    formData.append('session_id', sessionId)
    formData.append('file', file)
    return api.post('/interactions/image', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
      timeout: LLM_REQUEST_TIMEOUT_MS,
    })
  },
  audio: (sessionId: string, file: File) => {
    const formData = new FormData()
    formData.append('session_id', sessionId)
    formData.append('file', file)
    return api.post('/interactions/audio', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
      timeout: LLM_REQUEST_TIMEOUT_MS,
    })
  },
}

export const alertsApi = {
  list: (params?: {
    child_id?: string
    category?: string
    level?: string
    status?: string
    limit?: number
    offset?: number
  }) => api.get('/alerts', { params }),
  stats: (childId?: string) =>
    api.get('/alerts/stats', { params: { child_id: childId } }),
  get: (id: string) => api.get(`/alerts/${id}`),
  update: (id: string, data: AlertUpdateData) => api.patch(`/alerts/${id}`, data),
}

export const dashboardApi = {
  overview: () => api.get<DashboardOverviewResponse>('/dashboard/overview'),
  progress: (childId: string, subject?: string) =>
    api.get<ChildProgressResponse>(`/dashboard/progress/${childId}`, { params: { subject } }),
  subjectProgress: (childId: string) =>
    api.get<SubjectProgressItem[]>(`/dashboard/subject-progress/${childId}`),
}

export default api
