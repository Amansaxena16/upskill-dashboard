import { useEffect } from 'react'
import { useAppDispatch, useAppSelector } from '../../app/hooks'
import { dismiss, type Notice } from './notificationsSlice'

const LIFETIME_MS = { success: 4000, info: 4000, error: 7000 }

function Toast({ notice }: { notice: Notice }) {
  const dispatch = useAppDispatch()
  useEffect(() => {
    const t = setTimeout(() => dispatch(dismiss(notice.id)), LIFETIME_MS[notice.kind])
    return () => clearTimeout(t)
  }, [dispatch, notice.id, notice.kind])

  return (
    <div className={`toast toast--${notice.kind}`} role={notice.kind === 'error' ? 'alert' : 'status'}>
      <span className="toast__mark" aria-hidden>
        {notice.kind === 'success' ? '✓' : notice.kind === 'error' ? '!' : 'i'}
      </span>
      <span className="toast__msg">{notice.message}</span>
      <button className="toast__close" onClick={() => dispatch(dismiss(notice.id))} aria-label="Dismiss">
        ×
      </button>
    </div>
  )
}

export function Toaster() {
  const notices = useAppSelector((s) => s.notifications)
  return (
    <div className="toaster" aria-live="polite">
      {notices.map((n) => (
        <Toast key={n.id} notice={n} />
      ))}
    </div>
  )
}
