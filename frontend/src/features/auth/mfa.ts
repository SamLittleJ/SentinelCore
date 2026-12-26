import { apiRequest } from '@/lib/api'

/** What an authenticator app needs. The API returns it this once. */
export interface MfaSetup {
  // Base32, to type by hand.
  secret: string
  // For the QR code.
  otpauth_uri: string
}

/** The password was right; a code comes next. `setup` is there when the
 * account has no second factor yet and sets it up now. */
export interface MfaChallenge {
  status: 'mfa_required' | 'mfa_enrollment_required'
  challenge_token: string
  expires_in: number
  setup: MfaSetup | null
}

export interface MfaAnswer {
  challenge_token: string
  code: string
}

// The browser's session arrives as a cookie, so `token` is always null here.
export interface MfaSignedIn {
  token: null
  recovery_codes: string[] | null
}

export function answerMfaChallenge(answer: MfaAnswer): Promise<MfaSignedIn> {
  return apiRequest<MfaSignedIn>('/auth/mfa', { method: 'POST', body: answer })
}

export interface MfaStatus {
  enabled: boolean
  // The account's role must keep it on.
  required: boolean
  recovery_codes_left: number
}

export function fetchMyMfa(signal?: AbortSignal): Promise<MfaStatus> {
  return apiRequest<MfaStatus>('/users/me/mfa', { signal })
}

export function startMyMfa(currentPassword: string): Promise<MfaChallenge> {
  return apiRequest<MfaChallenge>('/users/me/mfa/enroll', {
    method: 'POST',
    body: { current_password: currentPassword },
  })
}

export function confirmMyMfa(answer: MfaAnswer): Promise<{ recovery_codes: string[] }> {
  return apiRequest<{ recovery_codes: string[] }>('/users/me/mfa/confirm', {
    method: 'POST',
    body: answer,
  })
}

export interface MfaConfirmation {
  current_password: string
  code: string
}

export function replaceMyRecoveryCodes(
  confirmation: MfaConfirmation,
): Promise<{ recovery_codes: string[] }> {
  return apiRequest<{ recovery_codes: string[] }>('/users/me/mfa/recovery-codes', {
    method: 'POST',
    body: confirmation,
  })
}

export function disableMyMfa(confirmation: MfaConfirmation): Promise<void> {
  return apiRequest<void>('/users/me/mfa/disable', { method: 'POST', body: confirmation })
}
