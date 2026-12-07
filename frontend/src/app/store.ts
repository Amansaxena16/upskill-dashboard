import { configureStore } from '@reduxjs/toolkit'
import { setupListeners } from '@reduxjs/toolkit/query'
import { upskillApi } from '../api/upskillApi'
import coachReducer from '../features/coach/coachSlice'
import { notificationListener } from '../features/notifications/listeners'
import notificationsReducer from '../features/notifications/notificationsSlice'

export const store = configureStore({
  reducer: {
    [upskillApi.reducerPath]: upskillApi.reducer,
    coach: coachReducer,
    notifications: notificationsReducer,
  },
  middleware: (getDefault) =>
    getDefault().prepend(notificationListener.middleware).concat(upskillApi.middleware),
})

// Refetch on window focus / reconnect, per the endpoint settings.
setupListeners(store.dispatch)

export type RootState = ReturnType<typeof store.getState>
export type AppDispatch = typeof store.dispatch
