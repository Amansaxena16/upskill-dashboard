import {
  fetchBaseQuery,
  type BaseQueryFn,
  type FetchArgs,
  type FetchBaseQueryError,
} from '@reduxjs/toolkit/query/react'
import type { ApiError } from './types'

const API_URL = import.meta.env.VITE_API_URL ?? '/api'

const rawBaseQuery = fetchBaseQuery({ baseUrl: API_URL, timeout: 10_000 })

const FALLBACK: Record<number, string> = {
  400: 'That request was not accepted.',
  403: 'You are not allowed to do that. Pick a coach and try again.',
  404: 'Not found. This learner may not be in your center.',
  409: 'That already happened. Refreshing should fix it.',
}

/** Turn any RTK Query / fetch failure into one readable ApiError. */
export function toApiError(error: FetchBaseQueryError): ApiError {
  switch (error.status) {
    case 'FETCH_ERROR':
      return { status: 'NETWORK', message: "Couldn't reach the server. Check your connection and try again." }
    case 'TIMEOUT_ERROR':
      return { status: 'TIMEOUT', message: 'The server took too long to answer. Try again.' }
    case 'PARSING_ERROR':
      return { status: 'PARSE', message: 'The server sent a response we could not read.' }
    case 'CUSTOM_ERROR':
      return { status: 'NETWORK', message: error.error }
  }
  const status = error.status
  const data = (error.data ?? {}) as Record<string, unknown>
  let message: string | undefined
  if (typeof data.detail === 'string') {
    message = data.detail
  } else {
    // DRF field errors: {"course_id": ["..."]} or {"course_id": "..."}
    const first = Object.values(data)[0]
    if (typeof first === 'string') message = first
    else if (Array.isArray(first) && typeof first[0] === 'string') message = first[0]
  }
  return {
    status,
    message: message ?? FALLBACK[status] ?? (status >= 500 ? 'The server hit a problem. Try again in a moment.' : `Request failed (${status}).`),
    code: typeof data.code === 'string' ? data.code : undefined,
  }
}

export const baseQuery: BaseQueryFn<string | FetchArgs, unknown, ApiError> = async (args, api, extra) => {
  const result = await rawBaseQuery(args, api, extra)
  if (result.error) return { error: toApiError(result.error), meta: result.meta }
  return result
}

/** Hooks can also report a SerializedError (an exception, not an HTTP failure). Normalise both. */
export function asApiError(error: unknown): ApiError | undefined {
  if (!error) return undefined
  const e = error as Partial<ApiError> & { message?: string }
  if (e.status !== undefined && typeof e.message === 'string') return e as ApiError
  return { status: 'PARSE', message: e.message ?? 'Something went wrong. Try again.' }
}
