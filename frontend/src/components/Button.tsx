import type { ButtonHTMLAttributes } from 'react'

interface Props extends ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: 'primary' | 'outline'
  block?: boolean
  loading?: boolean
  loadingText?: string
}

export function Button({ variant = 'primary', block, loading, loadingText, disabled, children, className, ...rest }: Props) {
  const classes = ['btn', `btn--${variant}`, block && 'btn--block', loading && 'btn--loading', className]
    .filter(Boolean)
    .join(' ')
  return (
    <button className={classes} disabled={disabled || loading} aria-busy={loading || undefined} {...rest}>
      {loading ? (
        <>
          <span className="btn__dots" aria-hidden>
            ···
          </span>{' '}
          {loadingText ?? children}
        </>
      ) : (
        children
      )}
    </button>
  )
}
