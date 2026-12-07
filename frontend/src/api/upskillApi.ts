import { createApi } from '@reduxjs/toolkit/query/react'
import { baseQuery } from './baseQuery'
import type { Coach, CoachNote, Meta, StudentDetail, StudentSummary } from './types'

const coachHeader = (coachId: number) => ({ 'X-Coach-Id': String(coachId) })

export interface StudentArgs {
  coachId: number
  studentId: number
}

export interface AddNoteArgs extends StudentArgs {
  body: string
}

export interface EnrollArgs extends StudentArgs {
  courseId: number
  courseTitle: string // only for the success message
  studentName: string
}

/**
 * Caching:
 *  - every learner query is keyed by coachId, so two coaches never share cached data;
 *  - the triage list and the desktop rail read the same cached list;
 *  - enroll writes its response (the updated learner) straight into the cache, then
 *    invalidates that coach's list so statuses/recommendations refresh.
 */
export const upskillApi = createApi({
  reducerPath: 'upskillApi',
  baseQuery,
  tagTypes: ['StudentList', 'Student', 'Notes'],
  keepUnusedDataFor: 120,
  refetchOnReconnect: true,
  endpoints: (build) => ({
    getMeta: build.query<Meta, void>({
      query: () => 'meta/',
      keepUnusedDataFor: 3600,
    }),
    getCoaches: build.query<Coach[], void>({
      query: () => 'coaches/',
      keepUnusedDataFor: 3600,
    }),
    getStudents: build.query<StudentSummary[], { coachId: number }>({
      query: ({ coachId }) => ({ url: 'students/', headers: coachHeader(coachId) }),
      providesTags: (_r, _e, { coachId }) => [{ type: 'StudentList', id: coachId }],
    }),
    getStudent: build.query<StudentDetail, StudentArgs>({
      query: ({ coachId, studentId }) => ({ url: `students/${studentId}/`, headers: coachHeader(coachId) }),
      providesTags: (_r, _e, { coachId, studentId }) => [{ type: 'Student', id: `${coachId}:${studentId}` }],
    }),
    getNotes: build.query<CoachNote[], StudentArgs>({
      query: ({ coachId, studentId }) => ({ url: `students/${studentId}/notes/`, headers: coachHeader(coachId) }),
      providesTags: (_r, _e, { coachId, studentId }) => [{ type: 'Notes', id: `${coachId}:${studentId}` }],
    }),
    addNote: build.mutation<CoachNote, AddNoteArgs>({
      query: ({ coachId, studentId, body }) => ({
        url: `students/${studentId}/notes/`,
        method: 'POST',
        headers: coachHeader(coachId),
        body: { body },
      }),
      // Notes list refetches; the list's "followed up" line and the learner's last_note too.
      invalidatesTags: (_r, error, { coachId, studentId }) =>
        error
          ? []
          : [
              { type: 'Notes', id: `${coachId}:${studentId}` },
              { type: 'StudentList', id: coachId },
              { type: 'Student', id: `${coachId}:${studentId}` },
            ],
    }),
    enroll: build.mutation<StudentDetail, EnrollArgs>({
      query: ({ coachId, studentId, courseId }) => ({
        url: `students/${studentId}/enrollments/`,
        method: 'POST',
        headers: coachHeader(coachId),
        body: { course_id: courseId },
      }),
      async onQueryStarted({ coachId, studentId }, { dispatch, queryFulfilled }) {
        try {
          const { data } = await queryFulfilled
          dispatch(upskillApi.util.upsertQueryData('getStudent', { coachId, studentId }, data))
        } catch {
          // Error is shown inline and as a toast (see notifications/listeners.ts).
        }
      },
      invalidatesTags: (_r, error, { coachId, studentId }) =>
        // A 409 means our cached view is stale: refetch this learner too.
        error?.status === 409
          ? [{ type: 'StudentList', id: coachId }, { type: 'Student', id: `${coachId}:${studentId}` }]
          : [{ type: 'StudentList', id: coachId }],
    }),
  }),
})

export const {
  useGetMetaQuery,
  useGetCoachesQuery,
  useGetStudentsQuery,
  useGetStudentQuery,
  useEnrollMutation,
  useGetNotesQuery,
  useAddNoteMutation,
} = upskillApi
