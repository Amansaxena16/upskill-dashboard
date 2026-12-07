import { useEffect, useRef } from 'react'

interface Props {
  value: string
  onChange: (v: string) => void
  onSubmit: () => void
}

/** "Jump to a learner". Press / anywhere to focus, Enter opens the first match. */
export function LearnerSearch({ value, onChange, onSubmit }: Props) {
  const ref = useRef<HTMLInputElement>(null)

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      const typing = e.target instanceof HTMLInputElement || e.target instanceof HTMLSelectElement
      if (e.key === '/' && !typing) {
        e.preventDefault()
        ref.current?.focus()
      }
    }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [])

  return (
    <form
      className="search"
      role="search"
      onSubmit={(e) => {
        e.preventDefault()
        onSubmit()
      }}
    >
      <span className="search__icon" aria-hidden>
        ↳
      </span>
      <input
        ref={ref}
        type="search"
        placeholder="Jump to a learner…"
        aria-label="Jump to a learner"
        value={value}
        onChange={(e) => onChange(e.target.value)}
      />
      <kbd className="search__kbd">/</kbd>
    </form>
  )
}
