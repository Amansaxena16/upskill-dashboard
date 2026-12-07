import { useState } from 'react'
import { asApiError } from '../../api/baseQuery'
import { useAddNoteMutation, useGetNotesQuery } from '../../api/upskillApi'
import type { Coach } from '../../api/types'
import { Button } from '../../components/Button'
import { EmptyState, ErrorState, Skeleton } from '../../components/States'
import { lastActiveLabel } from '../../lib/format'

const MAX = 500

interface Props {
  coach: Coach
  studentId: number
  firstName: string
  asOf: string
}

/** Add-on: coach follow-up log, so nobody chases the same learner twice. */
export function FollowUps({ coach, studentId, firstName, asOf }: Props) {
  const args = { coachId: coach.id, studentId }
  const notes = useGetNotesQuery(args)
  const [addNote, adding] = useAddNoteMutation()
  const [draft, setDraft] = useState('')
  const saveError = asApiError(adding.error)
  const tooLong = draft.length > MAX

  const onSave = async () => {
    const body = draft.trim()
    if (!body || tooLong) return
    try {
      await addNote({ ...args, body }).unwrap()
      setDraft('')
    } catch {
      // Shown inline below and as a toast.
    }
  }

  return (
    <div className="followups">
      <form
        className="followups__form"
        onSubmit={(e) => {
          e.preventDefault()
          onSave()
        }}
      >
        <label className="label" htmlFor="note-body">
          Log a follow-up with {firstName}
        </label>
        <textarea
          id="note-body"
          rows={2}
          value={draft}
          placeholder={`e.g. Messaged ${firstName}, restarting this weekend.`}
          onChange={(e) => setDraft(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === 'Enter' && (e.metaKey || e.ctrlKey)) onSave()
          }}
          aria-invalid={tooLong || undefined}
        />
        <div className="followups__bar">
          <span className={`mono small ${tooLong ? 'text-risk' : 'muted'}`}>
            {draft.length}/{MAX}
          </span>
          <Button
            type="submit"
            variant="outline"
            loading={adding.isLoading}
            loadingText="Saving…"
            disabled={!draft.trim() || tooLong}
          >
            Save follow-up
          </Button>
        </div>
        {saveError && (
          <p className="inline-error" role="alert">
            <span className="warn-line__icon" aria-hidden>
              !
            </span>
            {saveError.message}
          </p>
        )}
      </form>

      {notes.isLoading && <Skeleton width="70%" height={14} />}
      {notes.isError && (
        <ErrorState title="Couldn't load follow-ups." error={asApiError(notes.error)} onRetry={notes.refetch} />
      )}
      {notes.data && notes.data.length === 0 && <EmptyState>No follow-ups yet.</EmptyState>}
      {notes.data && notes.data.length > 0 && (
        <ol className="followups__list">
          {notes.data.map((n) => (
            <li key={n.id} className="followups__item">
              <span className="mono small muted">
                {lastActiveLabel(n.created_at, asOf)} · {n.coach.name}
              </span>
              <p>{n.body}</p>
            </li>
          ))}
        </ol>
      )}
    </div>
  )
}
