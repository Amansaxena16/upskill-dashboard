import { AtRiskHint } from '../../components/StatusBadge'
import { hoursLabel, lastActiveLabel } from '../../lib/format'

interface Props {
  lastActiveAt: string | null
  asOf: string
  atRiskInHours: number | null
  atRisk?: boolean
}

/** "8d ago" normally; exact "2d 15h ago" + "at risk in 9h" near the 72h boundary. */
export function LastActive({ lastActiveAt, asOf, atRiskInHours, atRisk }: Props) {
  const near = atRiskInHours !== null
  return (
    <span className="last-active">
      <span className={`mono${atRisk ? ' text-risk' : ''}`}>{lastActiveLabel(lastActiveAt, asOf, near)}</span>
      {near && <AtRiskHint label={hoursLabel(atRiskInHours)} />}
    </span>
  )
}
