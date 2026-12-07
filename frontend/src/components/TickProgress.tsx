interface Props {
  done: number
  total: number
  percent?: number
  showLabel?: boolean
}

/** One tick per lesson, filled = done. Replaces a generic progress bar. */
export function TickProgress({ done, total, percent, showLabel = true }: Props) {
  const pct = percent ?? Math.floor((done * 100) / total)
  return (
    <span className="ticks" role="img" aria-label={`${done} of ${total} lessons, ${pct}%`}>
      <span className="ticks__row" aria-hidden>
        {Array.from({ length: total }, (_, i) => (
          <span key={i} className={i < done ? 'tick tick--on' : 'tick'} />
        ))}
      </span>
      {showLabel && (
        <span className="mono ticks__label" aria-hidden>
          {done}/{total} · {pct}%
        </span>
      )}
    </span>
  )
}
