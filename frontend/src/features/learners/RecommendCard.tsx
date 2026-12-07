import type { ApiError, CourseRow, Recommendation } from '../../api/types'
import { Button } from '../../components/Button'
import { EmptyState } from '../../components/States'

interface Props {
  firstName: string
  rec: Recommendation | null
  current?: CourseRow // the enrolment, when the advice is to continue
  enrolling: boolean
  error?: ApiError
  onEnroll: () => void
}

/** Exactly one next move, with its reason. Enroll only appears for new courses. */
export function RecommendCard({ firstName, rec, current, enrolling, error, onEnroll }: Props) {
  if (!rec) {
    return <EmptyState>Nothing to recommend — {firstName} has taken every open course.</EmptyState>
  }
  const verb = rec.action === 'enroll' ? 'Enroll in' : 'Finish'
  return (
    <article className="next-move">
      <p className="label">Next move · for {firstName}</p>
      <h3 className="next-move__title serif">
        {verb} {rec.course.title}
      </h3>
      <p>{rec.reason}</p>
      {(rec.tip || current) && (
        <div className="next-move__foot">
          {rec.tip && (
            <p className="small">
              <strong>Tip:</strong> <span className="muted">{rec.tip}</span>
            </p>
          )}
          {current && (
            <p className="mono small muted">
              {current.completed_lessons} of {current.course.total_lessons} lessons done ·{' '}
              {current.course.total_lessons - current.completed_lessons} to go
            </p>
          )}
        </div>
      )}
      {rec.action === 'enroll' && (
        <div className="next-move__actions">
          <Button block loading={enrolling} loadingText="Enrolling…" onClick={onEnroll}>
            Enroll in {rec.course.title}
          </Button>
          {error && (
            <p className="inline-error" role="alert">
              <span className="warn-line__icon" aria-hidden>
                !
              </span>
              {error.code === 'already_enrolled' ? `${error.message} Refreshing your courses.` : error.message}
            </p>
          )}
        </div>
      )}
    </article>
  )
}
