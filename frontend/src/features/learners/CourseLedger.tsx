import type { CourseRow } from '../../api/types'
import { StatusBadge } from '../../components/StatusBadge'
import { EmptyState } from '../../components/States'
import { TickProgress } from '../../components/TickProgress'
import { inactiveDays } from '../../lib/format'
import { LastActive } from './LastActive'

interface Props {
  courses: CourseRow[]
  asOf: string
  newCourseId?: number | null
}

/** "My courses": a ledger table on desktop, stacked rows on phones (CSS only). */
export function CourseLedger({ courses, asOf, newCourseId }: Props) {
  if (!courses.length) {
    return <EmptyState>No courses yet. Start with the recommendation below.</EmptyState>
  }
  return (
    <div className="ledger" role="table" aria-label="Courses">
      <div className="ledger__head label" role="row">
        <span role="columnheader">Course</span>
        <span role="columnheader">Lessons</span>
        <span role="columnheader">Status</span>
        <span role="columnheader">Last active</span>
      </div>
      {courses.map((c) => {
        const isNew = c.course.id === newCourseId
        const warn = c.status !== 'completed' && c.missing_prerequisites.length > 0
        return (
          <div key={c.course.id} className={`ledger__row${isNew ? ' ledger__row--new' : ''}`} role="row">
            <span className="ledger__course" role="cell">
              <strong>{c.course.title}</strong>
              {isNew && <span className="new-flag mono"> NEW</span>}
              {warn && (
                <span className="warn-line">
                  <span className="warn-line__icon" aria-hidden>
                    !
                  </span>
                  Started before prerequisite{' '}
                  {c.missing_prerequisites.map((m) => `‘${m.title}’`).join(', ')} was complete.
                </span>
              )}
            </span>
            <span role="cell">
              <TickProgress done={c.completed_lessons} total={c.course.total_lessons} percent={c.percent} />
            </span>
            <span className="ledger__status" role="cell">
              <StatusBadge status={c.status} />
              {c.status === 'at_risk' && <span className="text-risk small">{inactiveDays(c.idle_hours)}</span>}
            </span>
            <span className="ledger__last" role="cell">
              {isNew ? (
                <span className="mono">just now</span>
              ) : c.status === 'completed' ? (
                <span className="mono muted">—</span>
              ) : (
                <LastActive
                  lastActiveAt={c.last_active_at}
                  asOf={asOf}
                  atRiskInHours={c.at_risk_in_hours}
                  atRisk={c.status === 'at_risk'}
                />
              )}
            </span>
          </div>
        )
      })}
    </div>
  )
}
