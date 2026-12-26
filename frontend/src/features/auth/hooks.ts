import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'

import { ApiError } from '@/lib/api'

import { fetchCurrentUser, logIn, logOut } from './api'
import { answerMfaChallenge } from './mfa'

export const currentUserQueryKey = ['auth', 'currentUser'] as const

export function isUnauthenticated(error: unknown): boolean {
  return error instanceof ApiError && error.status === 401
}

export function useCurrentUser() {
  return useQuery({
    queryKey: currentUserQueryKey,
    queryFn: ({ signal }) => fetchCurrentUser(signal),
    // 401/403 are answers, not failures worth retrying.
    retry: (failureCount, error) =>
      !(error instanceof ApiError && error.status < 500) && failureCount < 2,
    staleTime: 60_000,
  })
}

export function useLogIn() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: ({ email, password }: { email: string; password: string }) =>
      logIn(email, password),
    // The challenge is of no use once the page is gone.
    gcTime: 0,
    // A session that expired leaves its account's data cached; none of it may
    // show to whoever signs in next. The guard then loads the new account.
    onSuccess: () => queryClient.removeQueries(),
  })
}

/** The second step of a sign-in. The page drops nothing here: `useLogIn`
 * already did, and nobody was signed in since. */
export function useAnswerMfa() {
  return useMutation({
    mutationFn: answerMfaChallenge,
    // Recovery codes stay out of the cache.
    gcTime: 0,
  })
}

export function useLogOut() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: logOut,
    // Even if the request fails (for example an already expired session),
    // drop everything cached for the previous user.
    onSettled: () => queryClient.clear(),
  })
}
