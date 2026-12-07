import type { ReactNode } from 'react'

interface Props {
  children: ReactNode
  variant?: 'goal' | 'skill'
  checked?: boolean
  title?: string
}

/** Goal tags are quiet; skill tags are mono and outlined; ✓ marks an earned goal skill. */
export function Tag({ children, variant = 'goal', checked, title }: Props) {
  return (
    <span className={`tag tag--${variant}`} title={title}>
      {checked && <span aria-label="goal reached">✓ </span>}
      {children}
    </span>
  )
}

export function TagList({ items, variant }: { items: string[]; variant?: 'goal' | 'skill' }) {
  return (
    <span className="tag-list">
      {items.map((s) => (
        <Tag key={s} variant={variant}>
          {s}
        </Tag>
      ))}
    </span>
  )
}
