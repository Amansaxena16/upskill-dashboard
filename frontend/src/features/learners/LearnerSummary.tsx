import type { StudentDetail } from '../../api/types'
import { ActivityStrip } from '../../components/ActivityStrip'
import { StatusBadge } from '../../components/StatusBadge'
import { Tag, TagList } from '../../components/Tag'

export function LearnerSummary({ s, earnedPercent }: { s: StudentDetail; earnedPercent: number }) {
  const goalsEarned = s.earned_skills.some((k) => k.is_goal)
  return (
    <header className="summary">
      <p className="label">Learner · {s.center?.name ?? 'No center'}</p>
      <div className="summary__title">
        <h1 className="display">{s.name}</h1>
        <StatusBadge status={s.status} />
      </div>
      <div className="summary__grid">
        <div>
          <p className="label">Goals</p>
          {s.goals.length ? <TagList items={s.goals} /> : <span className="muted">No goals set.</span>}
        </div>
        <div>
          <p className="label">Earned skills</p>
          {s.earned_skills.length ? (
            <>
              <span className="tag-list">
                {s.earned_skills.map((k) => (
                  <Tag key={k.slug} variant="skill" checked={k.is_goal}>
                    {k.slug}
                  </Tag>
                ))}
              </span>
              {goalsEarned && <p className="hint muted">✓ = one of {s.name.split(' ')[0]}'s goal skills</p>}
            </>
          ) : (
            <p className="muted small">
              No skills earned yet — a skill is earned at <span className="mono">{earnedPercent}%</span> of a course that
              teaches it.
            </p>
          )}
        </div>
        <div>
          <p className="label">Active · last 7 days</p>
          <ActivityStrip days={s.activity.days} size="lg" showWeekdays />
        </div>
      </div>
    </header>
  )
}
