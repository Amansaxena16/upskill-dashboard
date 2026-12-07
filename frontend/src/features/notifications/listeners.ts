import { createListenerMiddleware, isRejectedWithValue } from '@reduxjs/toolkit'
import { upskillApi } from '../../api/upskillApi'
import type { ApiError } from '../../api/types'
import { notify } from './notificationsSlice'

/**
 * One place that turns API results into toasts, so components never have to.
 *  - enroll succeeded        -> success toast
 *  - any request failed      -> error toast with the server's message
 * Components still show errors inline where they happened (retry buttons, enroll card).
 */
export const notificationListener = createListenerMiddleware()

notificationListener.startListening({
  matcher: upskillApi.endpoints.enroll.matchFulfilled,
  effect: (action, api) => {
    const { studentName, courseTitle } = action.meta.arg.originalArgs
    api.dispatch(notify('success', `Enrolled ${studentName} in ${courseTitle}.`))
  },
})

notificationListener.startListening({
  matcher: upskillApi.endpoints.addNote.matchFulfilled,
  effect: (_action, api) => {
    api.dispatch(notify('success', 'Follow-up saved.'))
  },
})

notificationListener.startListening({
  matcher: isRejectedWithValue,
  effect: (action, api) => {
    const error = action.payload as ApiError | undefined
    if (!error?.message) return
    api.dispatch(notify('error', error.message))
  },
})
