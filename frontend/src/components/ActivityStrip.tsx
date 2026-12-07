import type { ActivityDay } from '../api/types'
import { weekdayInitial } from '../lib/format'

interface Props {
  days: ActivityDay[]
  size?: 'sm' | 'lg'
  showCount?: boolean
  showWeekdays?: boolean
}

/** 7 squares, oldest → newest, filled on active days. */
export function ActivityStrip({ days, size = 'sm', showCount = true, showWeekdays = false }: Props) {
  const active = days.filter((d) => d.active).length
  return (
    <span className={`strip strip--${size}`} role="img" aria-label={`Active ${active} of the last ${days.length} days`}>
      <span className="strip__days" aria-hidden>
        {days.map((d) => (
          <span key={d.date} className="strip__day" title={d.date}>
            <span className={d.active ? 'strip__sq strip__sq--on' : 'strip__sq'} />
            {showWeekdays && <span className="strip__wd">{weekdayInitial(d.date)}</span>}
          </span>
        ))}
      </span>
      {showCount && (
        <span className="mono strip__count" aria-hidden>
          {active}/{days.length}
        </span>
      )}
    </span>
  )
}
