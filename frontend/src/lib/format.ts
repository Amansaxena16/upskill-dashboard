const TZ = 'Asia/Kolkata'

/** YYYY-MM-DD of an instant in the center's timezone. */
function localDate(iso: string): string {
  return new Date(iso).toLocaleDateString('en-CA', { timeZone: TZ })
}

function dayDiff(fromIso: string, toIso: string): number {
  const a = Date.parse(localDate(fromIso))
  const b = Date.parse(localDate(toIso))
  return Math.round((b - a) / 86_400_000)
}

/**
 * "today", "1d ago", "8d ago" by calendar day. Near the at-risk boundary the
 * exact age is shown instead ("2d 15h ago") so it never reads like "3d ago, on track".
 */
export function lastActiveLabel(lastActive: string | null, asOf: string, exact = false): string {
  if (!lastActive) return '—'
  if (exact) {
    const hours = Math.round((Date.parse(asOf) - Date.parse(lastActive)) / 3_600_000)
    return `${Math.floor(hours / 24)}d ${hours % 24}h ago`
  }
  const days = dayDiff(lastActive, asOf)
  return days <= 0 ? 'today' : `${days}d ago`
}

export function hoursLabel(hours: number): string {
  if (hours < 1) return `${Math.max(1, Math.round(hours * 60))}m`
  return `${Math.floor(hours)}h`
}

export function inactiveDays(idleHours: number): string {
  const d = Math.floor(idleHours / 24)
  return `inactive ${d} day${d === 1 ? '' : 's'}`
}

export function asOfLabel(iso: string): string {
  const d = new Date(iso)
  const date = d.toLocaleDateString('en-GB', { timeZone: TZ, day: '2-digit', month: 'short', year: 'numeric' })
  const time = d.toLocaleTimeString('en-GB', { timeZone: TZ, hour: '2-digit', minute: '2-digit' })
  return `As of ${date}, ${time} IST`
}

export function weekdayInitial(isoDate: string): string {
  return new Date(`${isoDate}T12:00:00Z`).toLocaleDateString('en-GB', { weekday: 'narrow', timeZone: 'UTC' })
}

export function plural(n: number, word: string): string {
  return `${n} ${word}${n === 1 ? '' : 's'}`
}
