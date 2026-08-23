export type Role = 'CITIZEN' | 'OFFICER' | 'DEPARTMENT_ADMIN' | 'SUPER_ADMIN'

export interface User {
  id: string
  name: string
  mobile: string | null
  email: string | null
  role: Role
  preferred_language: string
}

export interface TokenResponse {
  access_token: string
  refresh_token: string
  token_type: string
  user: User
}

export interface Named {
  id: string
  name: string
  code?: string | null
}

export interface Attachment {
  id: string
  file_url: string
  file_name: string | null
  file_type: string | null
  ocr_text: string | null
  transcript: string | null
  ai_description: string | null
  uploaded_at: string
}

export interface StatusHistory {
  old_status: string | null
  new_status: string
  remarks: string | null
  created_at: string
}

export interface AIAnalysis {
  detected_language: string | null
  translated_text: string | null
  priority: string | null
  severity: number | null
  urgency_score: number | null
  affected_population: number | null
  location_risk: number | null
  priority_score: number | null
  sentiment: string | null
  summary: string | null
  confidence: number | null
  routing_reason: string | null
  model_name: string | null
  created_at: string
}

export interface Grievance {
  id: string
  grievance_number: string
  status: string
  priority: string | null
  severity: number | null
  sentiment: string | null
  original_text: string
  translated_text: string | null
  summary: string | null
  original_language: string | null
  address_text: string | null
  latitude: number | null
  longitude: number | null
  ai_confidence: number | null
  ai_routing_reason: string | null
  duplicate_of_id: string | null
  duplicate_score: number | null
  escalation_level: number
  submitted_at: string
  deadline: string | null
  resolved_at: string | null
  category: Named | null
  subcategory: Named | null
  department: Named | null
  ward: Named | null
  attachments: Attachment[]
}

export interface GrievanceDetail extends Grievance {
  history: StatusHistory[]
  analyses: AIAnalysis[]
  assigned_officer_name: string | null
  related_grievances: string[]
}

export interface Notification {
  id: string
  title: string
  message: string
  notification_type: string
  is_read: boolean
  grievance_id: string | null
  created_at: string
}

export interface CountItem {
  label: string
  count: number
}

export interface AnalyticsOverview {
  total: number
  pending: number
  in_progress: number
  resolved: number
  critical: number
  overdue: number
  duplicates: number
  average_resolution_hours: number | null
  resolution_rate: number
  by_status: CountItem[]
  by_priority: CountItem[]
  by_department: CountItem[]
  by_category: CountItem[]
  ai_accuracy: number | null
}

export interface Hotspot {
  latitude: number
  longitude: number
  count: number
  top_category: string | null
  ward: string | null
}
