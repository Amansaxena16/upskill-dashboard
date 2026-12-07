import { Link } from 'react-router-dom'
import type { StudentSummary } from '../../api/types'
import { ActivityStrip } from '../../components/ActivityStrip'
import { StatusBadge } from '../../components/StatusBadge'
import { TagList } from '../../components/Tag'
import { lastActiveLabel, plural } from '../../lib/format'
import { LastActive } from './LastActive'

/** One learner in the triage list. A grid row on desktop, a card on phones (CSS only). */
export function LearnerRow({ s, asOf }: { s: StudentSummary; asOf: string }) {
  const next = s.recommendation
  return (
    <Link to={`/learners/${s.id}`} className="learner-row">
      <span className="learner-row__name serif">{s.name}</span>
      <span className="learner-row__goals">
        <TagList items={s.goals} />
      </span>
      <span className="learner-row__status">
        <StatusBadge status={s.status} />
      </span>
      {/* display: contents on desktop (own grid columns), one wrapped line on phones */}
      <span className="learner-row__meta">
        <span className="learner-row__strip">
          <ActivityStrip days={s.activity.days} />
        </span>
        <span className="learner-row__courses mono">{plural(s.course_count, 'course')}</span>
        <span className="learner-row__last">
          <LastActive
            lastActiveAt={s.last_active_at}
            asOf={asOf}
            atRiskInHours={s.at_risk_in_hours}
            atRisk={s.status === 'at_risk'}
          />
        </span>
      </span>
      <span className="learner-row__next">
        {next ? (
          <>
            <span aria-hidden>→ </span>
            {next.action === 'enroll' ? 'Enroll in' : 'Finish'} {next.course.title}
          </>
        ) : (
          <span className="muted">Nothing left to recommend</span>
        )}
        {s.last_note && (
          <span className="followed-up mono" title={s.last_note.body}>
            followed up {lastActiveLabel(s.last_note.created_at, asOf)}
          </span>
        )}
      </span>
    </Link>
  )
}
