export const INVITE_PATH = '/invite'
export const RESET_PASSWORD_PATH = '/reset-password'

/** The link the person invited opens. The token sits in the fragment, which
 * browsers never send to a server, so it stays out of every access log. */
export function invitationLink(token: string, origin = window.location.origin): string {
  return `${origin}${INVITE_PATH}#${token}`
}

/** The password reset link an operator hands over, built the same way. */
export function passwordResetLink(token: string, origin = window.location.origin): string {
  return `${origin}${RESET_PASSWORD_PATH}#${token}`
}

/** The token from a link's fragment, or null when there is none. */
export function tokenFromHash(hash: string): string | null {
  const token = hash.replace(/^#/, '').trim()
  return token === '' ? null : token
}
