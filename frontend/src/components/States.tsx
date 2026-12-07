import type { ReactNode } from 'react'
import type { ApiError } from '../api/types'
import { Button } from './Button'

/** Skeleton lines in the layout's own shape; no spinners. */
export function Skeleton({ width = '100%', height = 12 }: { width?: number | string; height?: number }) {
  return <span className="skeleton" style={{ width, height }} aria-hidden />
}

export function SkeletonRows({ rows = 4, label }: { rows?: number; label: string }) {
  return (
    <div className="skeleton-rows" role="status" aria-live="polite">
      {Array.from({ length: rows }, (_, i) => (
        <div className="skeleton-rows__row" key={i}>
          <Skeleton width="30%" height={14} />
          <Skeleton width="20%" />
          <Skeleton width="12%" />
          <Skeleton width="10%" />
        </div>
      ))}
      <span className="label mono">{label}</span>
    </div>
  )
}

export function EmptyState({ children, action }: { children: ReactNode; action?: ReactNode }) {
  return (
    <div className="empty">
      <p>{children}</p>
      {action}
    </div>
  )
}

/** Inline, block-level error: the rest of the page stays usable. */
export function ErrorState({ error, title, onRetry }: { error: ApiError | undefined; title: string; onRetry?: () => void }) {
  return (
    <div className="error-block" role="alert">
      <span className="error-block__icon" aria-hidden>
        !
      </span>
      <div className="error-block__text">
        <strong>{title}</strong>
        {error?.message && <span className="muted"> {error.message}</span>}
      </div>
      {onRetry && (
        <Button variant="outline" onClick={onRetry}>
          Retry
        </Button>
      )}
    </div>
  )
}

export function Section({ title, count, children, id }: { title: string; count?: number; children: ReactNode; id?: string }) {
  return (
    <section className="section" aria-labelledby={id}>
      <h2 className="section__title" id={id}>
        {title}
        {count !== undefined && <span className="section__count mono">{count}</span>}
      </h2>
      {children}
    </section>
  )
}
