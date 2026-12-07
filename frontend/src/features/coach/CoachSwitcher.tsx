import { useNavigate } from 'react-router-dom'
import type { Coach } from '../../api/types'
import { useAppDispatch } from '../../app/hooks'
import { coachSelected } from './coachSlice'

export function CoachSwitcher({ coach, coaches }: { coach: Coach; coaches: Coach[] }) {
  const dispatch = useAppDispatch()
  const navigate = useNavigate()
  return (
    <label className="coach-switch">
      <span className="sr-only">Viewing as coach</span>
      <select
        value={coach.id}
        onChange={(e) => {
          dispatch(coachSelected(Number(e.target.value)))
          navigate('/') // the open learner may belong to the other center
        }}
      >
        {coaches.map((c) => (
          <option key={c.id} value={c.id}>
            {c.name} · {c.center.name}
          </option>
        ))}
      </select>
    </label>
  )
}
