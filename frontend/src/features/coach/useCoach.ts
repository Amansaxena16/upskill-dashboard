import { useEffect } from 'react'
import { useGetCoachesQuery } from '../../api/upskillApi'
import { useAppDispatch, useAppSelector } from '../../app/hooks'
import { coachSelected } from './coachSlice'

/**
 * The coach the dashboard acts as. There is no login in this take-home, so the
 * choice is a switcher; a stored id that no longer exists (e.g. after a re-seed)
 * falls back to the first coach.
 */
export function useCoach() {
  const dispatch = useAppDispatch()
  const storedId = useAppSelector((s) => s.coach.coachId)
  const query = useGetCoachesQuery()
  const coaches = query.data ?? []
  const coach = coaches.find((c) => c.id === storedId) ?? coaches[0] ?? null

  useEffect(() => {
    if (coach && coach.id !== storedId) dispatch(coachSelected(coach.id))
  }, [coach, storedId, dispatch])

  return { coach, coaches, ...query }
}
