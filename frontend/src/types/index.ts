// Devoirs IA - TypeScript Types

export interface User {
  id: string
  email: string
  full_name: string | null
  is_active: boolean
  is_verified: boolean
  notification_email: boolean
  notification_push: boolean
  alert_threshold: 'low' | 'medium' | 'high'
  digest_frequency: 'immediate' | 'daily' | 'weekly'
  created_at: string
  last_login_at: string | null
  must_change_password: boolean
}

export interface Child {
  id: string
  parent_id: string
  first_name: string
  age: number | null
  school_level: SchoolLevel | null
  avatar: string | null
  language: string
  preferred_subjects: string[]
  difficulty_preference: 'easy' | 'medium' | 'hard' | 'adaptive'
  enable_recitation: boolean
  enable_tts: boolean
  created_at: string
  last_active_at: string | null
  child_code: string  // Code d'accès unique pour l'enfant (QR/URL)
}

export type SchoolLevel =
  | 'CP' | 'CE1' | 'CE2' | 'CM1' | 'CM2'
  | '6eme' | '5eme' | '4eme' | '3eme'
  | '2nde' | '1ere' | 'terminale'
  | 'autre'

export interface Session {
  id: string
  child_id: string
  subject: Subject
  topic: string | null
  status: SessionStatus
  total_interactions: number
  correct_answers: number
  hints_given: number
  recitations_completed: number
  parent_summary: string | null
  skills_worked: string[]
  difficulties_noted: string[]
  started_at: string
  ended_at: string | null
  duration_seconds: number | null
}

export type Subject =
  | 'mathematiques' | 'francais' | 'anglais' | 'histoire' | 'geographie'
  | 'sciences' | 'physique_chimie' | 'svt' | 'technologie'
  | 'culture_generale' | 'autre'

export type SessionStatus = 'active' | 'completed' | 'abandoned' | 'paused'

export interface Interaction {
  id: string
  session_id: string
  type: InteractionType
  source: InteractionSource
  input_text: string | null
  input_ref: string | null
  output_text: string | null
  pedagogical_action: string | null
  is_correct: boolean | null
  created_at: string
}

export type InteractionType = 'text' | 'image' | 'audio'
export type InteractionSource = 'child' | 'ai' | 'system'

export interface Alert {
  id: string
  child_id: string
  session_id: string | null
  interaction_id: string | null
  category: AlertCategory
  level: AlertLevel
  status: AlertStatus
  excerpt: string
  detection_method: string
  confidence_score: number
  email_sent: boolean
  email_sent_at: string | null
  resolved_by: string | null
  resolved_at: string | null
  resolution_note: string | null
  created_at: string
  updated_at: string
}

export type AlertCategory =
  | 'sexual' | 'drugs' | 'alcohol' | 'harassment'
  | 'violence' | 'self_harm' | 'radicalization' | 'other'

export type AlertLevel = 'low' | 'medium' | 'high'
export type AlertStatus = 'new' | 'read' | 'resolved' | 'false_positive'

export interface Progression {
  id: string
  child_id: string
  subject: Subject
  notion: string
  mastery_level: MasteryLevel
  confidence_score: number
  total_attempts: number
  correct_attempts: number
  hints_needed: number
  recitations_done: number
  last_activity_at: string | null
  success_rate: number
}

export type MasteryLevel = 'not_started' | 'in_progress' | 'acquired' | 'mastered' | 'difficult'

// API Response types
export interface ApiResponse<T> {
  data: T
  meta?: Record<string, unknown>
}

export interface PaginatedResponse<T> {
  items: T[]
  total: number
  page: number
  page_size: number
  total_pages: number
}

// Form types
export interface LoginForm {
  email: string
  password: string
}

export interface RegisterForm {
  email: string
  password: string
  full_name: string
}

export interface ChildForm {
  first_name: string
  age?: number
  school_level?: SchoolLevel
  avatar?: string
  preferred_subjects?: string[]
  difficulty_preference?: 'easy' | 'medium' | 'hard' | 'adaptive'
  enable_recitation?: boolean
  enable_tts?: boolean
}

export interface SessionForm {
  child_id: string
  subject: Subject
  topic?: string
}

// Extended types with stats
export interface ChildWithStats extends Child {
  total_sessions: number
  total_interactions: number
  current_streak: number
  favorite_subject: string | null
}

export interface DashboardOverviewResponse {
  total_children: number
  total_sessions: number
  total_sessions_today: number
  total_sessions_week: number
  total_sessions_month: number
  total_interactions: number
  alerts_unread: number
}