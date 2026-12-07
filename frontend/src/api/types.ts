// Shapes returned by the Django API (backend/learning/api.py).

export type CourseStatus = 'completed' | 'on_track' | 'at_risk'
export type LearnerStatus = 'at_risk' | 'on_track' | 'not_started' | 'all_complete'

export interface CourseRef {
  id: number
  code: string
  title: string
  total_lessons: number
}

export interface Recommendation {
  course: CourseRef
  action: 'enroll' | 'continue'
  reason: string
  tip: string | null
  goal_skills: string[]
}

export interface ActivityDay {
  date: string // YYYY-MM-DD in the center's timezone
  active: boolean
}

export interface CoachNote {
  id: number
  body: string
  created_at: string
  coach: { id: number; name: string }
}

export interface StudentSummary {
  id: number
  code: string
  name: string
  center: { code: string; name: string } | null
  goals: string[]
  status: LearnerStatus
  activity: { days: ActivityDay[]; active_days: number }
  course_count: number
  at_risk_count: number
  last_active_at: string | null
  at_risk_in_hours: number | null
  recommendation: Recommendation | null
  last_note: CoachNote | null
}

export interface CourseRow {
  course: CourseRef
  skills: string[]
  completed_lessons: number
  percent: number
  status: CourseStatus
  enrolled_at: string
  last_active_at: string | null
  idle_hours: number
  at_risk_in_hours: number | null
  missing_prerequisites: CourseRef[]
}

export interface StudentDetail extends StudentSummary {
  earned_skills: { slug: string; is_goal: boolean }[]
  courses: CourseRow[]
}

export interface Coach {
  id: number
  name: string
  center: { code: string; name: string }
}

export interface Meta {
  as_of: string
  skill_earned_percent: number
  at_risk_after_hours: number
}

/** Every failed request is turned into this one shape (see api/baseQuery.ts). */
export interface ApiError {
  status: number | 'NETWORK' | 'TIMEOUT' | 'PARSE'
  message: string
  code?: string
}
