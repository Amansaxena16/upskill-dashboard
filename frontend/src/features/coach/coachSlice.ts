import { createSlice, type PayloadAction } from '@reduxjs/toolkit'

const STORAGE_KEY = 'upskill.coachId'

function readStored(): number | null {
  try {
    const raw = localStorage.getItem(STORAGE_KEY)
    return raw ? Number(raw) || null : null
  } catch {
    return null
  }
}

interface CoachState {
  coachId: number | null
}

const coachSlice = createSlice({
  name: 'coach',
  initialState: { coachId: readStored() } as CoachState,
  reducers: {
    coachSelected(state, action: PayloadAction<number | null>) {
      state.coachId = action.payload
      try {
        if (action.payload === null) localStorage.removeItem(STORAGE_KEY)
        else localStorage.setItem(STORAGE_KEY, String(action.payload))
      } catch {
        // Private mode etc.: selection just won't persist.
      }
    },
  },
})

export const { coachSelected } = coachSlice.actions
export default coachSlice.reducer
