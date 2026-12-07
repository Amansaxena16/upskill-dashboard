import { createSlice, nanoid, type PayloadAction } from '@reduxjs/toolkit'

export type NoticeKind = 'success' | 'error' | 'info'

export interface Notice {
  id: string
  kind: NoticeKind
  message: string
}

const MAX_VISIBLE = 3

const notificationsSlice = createSlice({
  name: 'notifications',
  initialState: [] as Notice[],
  reducers: {
    notify: {
      reducer(state, action: PayloadAction<Notice>) {
        // Same message already on screen: don't stack duplicates.
        if (state.some((n) => n.message === action.payload.message)) return
        state.push(action.payload)
        if (state.length > MAX_VISIBLE) state.shift()
      },
      prepare(kind: NoticeKind, message: string) {
        return { payload: { id: nanoid(), kind, message } }
      },
    },
    dismiss(state, action: PayloadAction<string>) {
      return state.filter((n) => n.id !== action.payload)
    },
  },
})

export const { notify, dismiss } = notificationsSlice.actions
export default notificationsSlice.reducer
