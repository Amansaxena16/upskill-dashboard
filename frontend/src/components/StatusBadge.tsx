import type { CourseStatus, LearnerStatus } from '../api/types'

const LABEL: Record<CourseStatus | LearnerStatus, string> = {
  at_risk: 'At risk',
  on_track: 'On track',
  completed: 'Completed',
  all_complete: 'All done',
  not_started: 'Not started',
}

const TONE: Record<CourseStatus | LearnerStatus, string> = {
  at_risk: 'risk',
  on_track: 'ok',
  completed: 'done',
  all_complete: 'done',
  not_started: 'muted',
}

export function StatusBadge({ status }: { status: CourseStatus | LearnerStatus }) {
  const tone = TONE[status]
  return (
    <span className={`badge badge--${tone}`}>
      <span className="badge__mark" aria-hidden>
        {tone === 'done' ? '✓' : '■'}
      </span>
      {LABEL[status]}
    </span>
  )
}

/** Shown when a learner is on track but 48-72h idle. */
export function AtRiskHint({ label }: { label: string }) {
  return <span className="hint-risk">at risk in {label}</span>
}
