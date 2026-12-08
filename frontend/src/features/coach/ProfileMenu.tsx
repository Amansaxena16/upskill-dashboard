import { useEffect, useId, useRef, useState, type KeyboardEvent as ReactKeyboardEvent } from 'react'
import { useLocation, useNavigate } from 'react-router-dom'
import type { Coach } from '../../api/types'
import { useAppDispatch } from '../../app/hooks'
import { coachSelected } from './coachSlice'

function initials(name: string) {
  const words = name.replace(/^coach\s+/i, '').trim().split(/\s+/)
  return words
    .slice(0, 2)
    .map((w) => w[0]?.toUpperCase() ?? '')
    .join('')
}

export function Avatar({ coach, size = 32 }: { coach: Coach; size?: number }) {
  return (
    <span className="avatar" data-center={coach.center.code} style={{ width: size, height: size }} aria-hidden>
      {initials(coach.name)}
    </span>
  )
}

/**
 * Top-right profile: who the dashboard is acting as, and a menu to switch coach.
 * There is no login in this take-home, so switching coach stands in for signing in
 * as someone else. Closes on outside click, Escape, or after choosing.
 */
export function ProfileMenu({ coach, coaches }: { coach: Coach; coaches: Coach[] }) {
  const dispatch = useAppDispatch()
  const navigate = useNavigate()
  const [open, setOpen] = useState(false)
  const rootRef = useRef<HTMLDivElement>(null)
  const buttonRef = useRef<HTMLButtonElement>(null)
  const menuId = useId()
  const { pathname } = useLocation()
  // Switching on a learner page: leave the page first, then switch coach. Otherwise the
  // open learner is re-fetched as the new coach and fails (it's in another center).
  const pendingCoachId = useRef<number | null>(null)

  useEffect(() => {
    if (pendingCoachId.current === null || pathname !== '/') return
    dispatch(coachSelected(pendingCoachId.current))
    pendingCoachId.current = null
  }, [pathname, dispatch])

  useEffect(() => {
    if (!open) return
    const onPointer = (e: PointerEvent) => {
      if (!rootRef.current?.contains(e.target as Node)) setOpen(false)
    }
    const onKey = (e: KeyboardEvent) => {
      if (e.key === 'Escape') {
        setOpen(false)
        buttonRef.current?.focus()
      }
    }
    document.addEventListener('pointerdown', onPointer)
    document.addEventListener('keydown', onKey)
    // Focus the current coach so arrow keys start from there.
    rootRef.current?.querySelector<HTMLButtonElement>('[aria-checked="true"]')?.focus()
    return () => {
      document.removeEventListener('pointerdown', onPointer)
      document.removeEventListener('keydown', onKey)
    }
  }, [open])

  const choose = (c: Coach) => {
    setOpen(false)
    buttonRef.current?.focus()
    if (c.id === coach.id) return
    if (pathname === '/') {
      dispatch(coachSelected(c.id))
    } else {
      pendingCoachId.current = c.id
      navigate('/')
    }
  }

  const onMenuKey = (e: ReactKeyboardEvent) => {
    if (e.key !== 'ArrowDown' && e.key !== 'ArrowUp') return
    e.preventDefault()
    const items = [...(rootRef.current?.querySelectorAll<HTMLButtonElement>('[role="menuitemradio"]') ?? [])]
    const i = items.indexOf(document.activeElement as HTMLButtonElement)
    const next = e.key === 'ArrowDown' ? (i + 1) % items.length : (i - 1 + items.length) % items.length
    items[next]?.focus()
  }

  return (
    <div className="profile" ref={rootRef}>
      <button
        ref={buttonRef}
        type="button"
        className="profile__button"
        aria-haspopup="menu"
        aria-expanded={open}
        aria-controls={menuId}
        onClick={() => setOpen((o) => !o)}
      >
        <Avatar coach={coach} />
        <span className="profile__who">
          <span className="profile__name">{coach.name}</span>
          <span className="profile__center">{coach.center.name}</span>
        </span>
        <span className="profile__chevron" aria-hidden>
          ▾
        </span>
      </button>

      {open && (
        <div className="profile__menu" id={menuId} role="menu" aria-label="Switch coach" onKeyDown={onMenuKey}>
          <div className="profile__menu-head">
            <span className="label">Viewing as</span>
          </div>
          {coaches.map((c) => {
            const current = c.id === coach.id
            return (
              <button
                key={c.id}
                type="button"
                role="menuitemradio"
                aria-checked={current}
                className="profile__item"
                onClick={() => choose(c)}
              >
                <Avatar coach={c} size={36} />
                <span className="profile__who">
                  <span className="profile__name">{c.name}</span>
                  <span className="profile__center">{c.center.name}</span>
                </span>
                <span className="profile__check" aria-hidden>
                  {current ? '✓' : ''}
                </span>
              </button>
            )
          })}
          <p className="profile__note">Each coach sees only the learners in their center.</p>
        </div>
      )}
    </div>
  )
}
