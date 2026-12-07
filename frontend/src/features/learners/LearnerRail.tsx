import { NavLink } from 'react-router-dom'
import { useGetStudentsQuery } from '../../api/upskillApi'
import type { Coach } from '../../api/types'
import { ActivityStrip } from '../../components/ActivityStrip'
import { Skeleton } from '../../components/States'
import { lastActiveLabel } from '../../lib/format'

/** Desktop side list on the learner page. Reads the same cached list as the triage page. */
export function LearnerRail({ coach, asOf }: { coach: Coach; asOf: string }) {
  const { data, isLoading } = useGetStudentsQuery({ coachId: coach.id })
  return (
    <nav className="rail" aria-label="Learners">
      <NavLink to="/" end className="rail__back label">
        ← All learners {data && `· ${data.length}`}
      </NavLink>
      {isLoading &&
        Array.from({ length: 4 }, (_, i) => (
          <div key={i} className="rail__item">
            <Skeleton width="60%" height={14} />
          </div>
        ))}
      {data?.map((s) => (
        <NavLink key={s.id} to={`/learners/${s.id}`} className="rail__item">
          <span className={`rail__dot dot--${s.status}`} aria-hidden />
          <span className="rail__name serif">{s.name}</span>
          <span className={`rail__when mono${s.status === 'at_risk' ? ' text-risk' : ''}`}>
            {lastActiveLabel(s.last_active_at, asOf, s.at_risk_in_hours !== null)}
          </span>
          <span className="rail__strip">
            <ActivityStrip days={s.activity.days} showCount={false} />
          </span>
        </NavLink>
      ))}
    </nav>
  )
}
