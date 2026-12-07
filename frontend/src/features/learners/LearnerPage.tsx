import { useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { asApiError } from '../../api/baseQuery'
import { useEnrollMutation, useGetMetaQuery, useGetStudentQuery } from '../../api/upskillApi'
import type { Coach, StudentDetail } from '../../api/types'
import { ErrorState, Section, SkeletonRows } from '../../components/States'
import { CourseLedger } from './CourseLedger'
import { FollowUps } from './FollowUps'
import { LearnerRail } from './LearnerRail'
import { LearnerSummary } from './LearnerSummary'
import { RecommendCard } from './RecommendCard'

export function LearnerPage({ coach, asOf }: { coach: Coach; asOf: string }) {
  const studentId = Number(useParams().studentId)
  return (
    <div className="learner-layout">
      <LearnerRail coach={coach} asOf={asOf} />
      <div className="learner-main">
        <Link to="/" className="back-link">
          ‹ Learners
        </Link>
        {Number.isInteger(studentId) && studentId > 0 ? (
          // key: a different learner gets a fresh enroll state
          <LearnerDetail key={`${coach.id}:${studentId}`} coach={coach} studentId={studentId} asOf={asOf} />
        ) : (
          <ErrorState title="That learner link is not valid." error={undefined} />
        )}
      </div>
    </div>
  )
}

function LearnerDetail({ coach, studentId, asOf }: { coach: Coach; studentId: number; asOf: string }) {
  const { data, isLoading, isError, error: rawError, refetch } = useGetStudentQuery({ coachId: coach.id, studentId })
  const error = asApiError(rawError)

  if (isLoading) return <SkeletonRows rows={5} label="Loading learner…" />
  if (isError || !data) {
    const notHere = error?.status === 404
    return (
      <ErrorState
        title={notHere ? `This learner isn't in ${coach.center.name}.` : "Couldn't load this learner."}
        error={notHere ? undefined : error}
        onRetry={notHere ? undefined : refetch}
      />
    )
  }
  return <LearnerBody s={data} coach={coach} asOf={asOf} />
}

function LearnerBody({ s, coach, asOf }: { s: StudentDetail; coach: Coach; asOf: string }) {
  const meta = useGetMetaQuery()
  const [enroll, enrollState] = useEnrollMutation()
  const [newCourseId, setNewCourseId] = useState<number | null>(null)
  const firstName = s.name.split(' ')[0]
  const rec = s.recommendation
  const current = rec ? s.courses.find((c) => c.course.id === rec.course.id) : undefined

  const onEnroll = async () => {
    if (!rec) return
    try {
      await enroll({
        coachId: coach.id,
        studentId: s.id,
        courseId: rec.course.id,
        courseTitle: rec.course.title,
        studentName: firstName,
      }).unwrap()
      setNewCourseId(rec.course.id)
    } catch {
      // Shown inline under the button and as a toast.
    }
  }

  return (
    <div className="learner-body">
      <LearnerSummary s={s} earnedPercent={meta.data?.skill_earned_percent ?? 80} />

      <Section title="My courses" count={s.courses.length} id="courses-heading">
        {newCourseId && (
          <p className="success-line" role="status">
            ✓ Enrolled {firstName} in {s.courses.find((c) => c.course.id === newCourseId)?.course.title}
          </p>
        )}
        <CourseLedger courses={s.courses} asOf={asOf} newCourseId={newCourseId} />
      </Section>

      <Section title="Recommend next" id="next-heading">
        <RecommendCard
          firstName={firstName}
          rec={rec}
          current={current}
          enrolling={enrollState.isLoading}
          error={asApiError(enrollState.error)}
          onEnroll={onEnroll}
        />
      </Section>

      <Section title="Follow-ups" id="followups-heading">
        <FollowUps coach={coach} studentId={s.id} firstName={firstName} asOf={asOf} />
      </Section>
    </div>
  )
}
