import { useState } from 'react'
import { Link, Route, Routes } from 'react-router-dom'
import { asApiError } from '../api/baseQuery'
import { useGetMetaQuery } from '../api/upskillApi'
import { EmptyState, ErrorState, SkeletonRows } from '../components/States'
import { CoachSwitcher } from '../features/coach/CoachSwitcher'
import { useCoach } from '../features/coach/useCoach'
import { LearnerPage } from '../features/learners/LearnerPage'
import { TriagePage } from '../features/learners/TriagePage'
import { Toaster } from '../features/notifications/Toaster'
import { asOfLabel } from '../lib/format'

export function AppShell() {
  const { coach, coaches, isLoading, isError, error, refetch } = useCoach()
  const meta = useGetMetaQuery()
  const [loadedAt] = useState(() => new Date().toISOString())
  const asOf = meta.data?.as_of ?? loadedAt

  let body
  if (isLoading) body = <SkeletonRows label="Loading coaches…" />
  else if (isError) body = <ErrorState title="Couldn't load the dashboard." error={asApiError(error)} onRetry={refetch} />
  else if (!coach) body = <EmptyState>No coaches yet. Run <code>python manage.py seed_demo</code>.</EmptyState>
  else
    body = (
      <Routes>
        <Route path="/" element={<TriagePage coach={coach} asOf={asOf} />} />
        <Route path="/learners/:studentId" element={<LearnerPage coach={coach} asOf={asOf} />} />
        <Route path="*" element={<EmptyState action={<Link to="/">Back to learners</Link>}>Page not found.</EmptyState>} />
      </Routes>
    )

  return (
    <div className="app">
      <header className="app-header">
        <Link to="/" className="wordmark">
          Upskill
        </Link>
        {coach && <CoachSwitcher coach={coach} coaches={coaches} />}
        {meta.data && (
          <span className="stamp mono" title="All statuses are computed at this moment (UPSKILL_AS_OF).">
            {asOfLabel(meta.data.as_of)}
          </span>
        )}
      </header>
      <main className="app-main">{body}</main>
      <Toaster />
    </div>
  )
}
