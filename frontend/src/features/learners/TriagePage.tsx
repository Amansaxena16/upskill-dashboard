import { useMemo, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { asApiError } from '../../api/baseQuery'
import { useGetStudentsQuery } from '../../api/upskillApi'
import type { Coach, LearnerStatus, StudentSummary } from '../../api/types'
import { EmptyState, ErrorState, SkeletonRows } from '../../components/States'
import { plural } from '../../lib/format'
import { LearnerRow } from './LearnerRow'
import { LearnerSearch } from './LearnerSearch'

const GROUPS: { status: LearnerStatus; label: string }[] = [
  { status: 'at_risk', label: 'At risk' },
  { status: 'on_track', label: 'On track' },
  { status: 'not_started', label: 'Not started' },
  { status: 'all_complete', label: 'All courses done' },
]

/** Coach home: who needs attention today. The API already sorts at-risk first. */
export function TriagePage({ coach, asOf }: { coach: Coach; asOf: string }) {
  const navigate = useNavigate()
  const [query, setQuery] = useState('')
  const { data, isLoading, isFetching, isError, error, refetch } = useGetStudentsQuery({ coachId: coach.id })

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase()
    return (data ?? []).filter((s) => !q || s.name.toLowerCase().includes(q))
  }, [data, query])

  const counts = useMemo(() => {
    const all = data ?? []
    return {
      atRisk: all.filter((s) => s.status === 'at_risk').length,
      onTrack: all.filter((s) => s.status === 'on_track').length,
      enrolments: all.reduce((n, s) => n + s.course_count, 0),
    }
  }, [data])

  return (
    <div className="page">
      <div className="page-head">
        <div>
          <h1 className="display">Your learners</h1>
          {data && (
            <p className="mono page-head__counts">
              {plural(data.length, 'learner')} · <span className="text-risk">{counts.atRisk} at risk</span> ·{' '}
              <span className="text-ok">{counts.onTrack} on track</span> · {plural(counts.enrolments, 'enrolment')}
              {isFetching && !isLoading && <span className="muted"> · refreshing…</span>}
            </p>
          )}
        </div>
        <LearnerSearch
          value={query}
          onChange={setQuery}
          onSubmit={() => filtered[0] && navigate(`/learners/${filtered[0].id}`)}
        />
      </div>

      {isLoading && <SkeletonRows rows={4} label="Loading learners…" />}
      {isError && <ErrorState title={`Couldn't load ${coach.center.name}'s learners.`} error={asApiError(error)} onRetry={refetch} />}
      {data && data.length === 0 && <EmptyState>No learners in {coach.center.name} yet.</EmptyState>}
      {data && data.length > 0 && filtered.length === 0 && <EmptyState>No learner matches “{query}”.</EmptyState>}

      {filtered.length > 0 && (
        <div className="learner-table">
          <div className="learner-table__head label" aria-hidden>
            <span>Learner</span>
            <span>Goals</span>
            <span>Active · last 7d</span>
            <span>Courses</span>
            <span>Status</span>
            <span>Last active</span>
            <span>Next move</span>
          </div>
          {GROUPS.map(({ status, label }) => {
            const rows: StudentSummary[] = filtered.filter((s) => s.status === status)
            if (!rows.length) return null
            return (
              <div key={status} className="learner-group">
                <div className={`learner-group__label label group--${status}`}>
                  {label} — {rows.length}
                </div>
                {rows.map((s) => (
                  <LearnerRow key={s.id} s={s} asOf={asOf} />
                ))}
              </div>
            )
          })}
          <p className="footnote muted">Sorted: at risk first, then fewest active days. A learner's status is their worst course status.</p>
        </div>
      )}
    </div>
  )
}
