import type { Page, SecurityEventType, Severity } from '@/features/account/api'
import type { Role, User } from '@/features/auth/api'
import { apiRequest } from '@/lib/api'

export const AUDIT_EVENT_TYPES = [
  'user_registered',
  'login_success',
  'login_failed',
  'admin_endpoint_accessed',
  'user_role_changed',
  'user_activated',
  'user_deactivated',
  'login_locked',
  'login_blocked',
  'audit_logs_viewed',
  'security_events_viewed',
  'session_revoked',
  'all_sessions_revoked',
  'other_sessions_revoked',
  'users_viewed',
  'account_locked',
  'account_unlocked',
  'api_key_created',
  'api_key_revoked',
  'api_keys_viewed',
  'invitation_created',
  'invitation_revoked',
  'invitations_viewed',
  'organization_created',
  'organization_renamed',
  'organization_suspended',
  'organization_reactivated',
  'organizations_viewed',
  'login_address_limited',
  'password_changed',
  'password_reset_created',
  'password_reset',
  'mfa_enabled',
  'mfa_disabled',
  'mfa_reset',
  'mfa_code_failed',
  'recovery_code_used',
  'recovery_codes_regenerated',
] as const
export type AuditEventType = (typeof AUDIT_EVENT_TYPES)[number]

/** A security event with the operator details the personal view leaves out. */
export interface SecurityEvent {
  id: number
  event_type: SecurityEventType
  severity: Severity
  // The actor, or the account a failed login named.
  user_id: number | null
  // The account an operator acted on.
  target_user_id: number | null
  email: string | null
  ip_address: string | null
  source: string
  // Written by the backend for operators, in English.
  message: string
  created_at: string
  // For alerts, when the event that raised them happened; created_at is when
  // they were raised. Null for other events.
  occurred_at: string | null
  // The MITRE ATT&CK technique a detection stands for, e.g. "T1110.003".
  mitre_technique: string | null
  // Null for the platform's own records.
  organization_id: number | null
}

export interface AuditLog {
  id: number
  event_type: AuditEventType
  user_id: number | null
  target_user_id: number | null
  email: string | null
  ip_address: string | null
  message: string | null
  created_at: string
  // Null for the platform's own records.
  organization_id: number | null
}

/** Filters shared by both logs; the API matches email and IP exactly. */
export interface LogQuery {
  since?: string
  email?: string
  ipAddress?: string
  userId?: number
  targetUserId?: number
  beforeId?: number | null
  // Page size; the API defaults to 50.
  limit?: number
  // The platform owner's choice; nobody else may send it.
  organizationId?: number | null
}

export interface SecurityEventQuery extends LogQuery {
  eventType?: readonly SecurityEventType[]
  severity?: readonly Severity[]
}

export interface AuditLogQuery extends LogQuery {
  eventType?: readonly AuditEventType[]
}

function logParams(query: LogQuery): URLSearchParams {
  const params = new URLSearchParams()
  if (query.since) params.set('since', query.since)
  if (query.email) params.set('email', query.email)
  if (query.ipAddress) params.set('ip_address', query.ipAddress)
  if (query.userId !== undefined) params.set('user_id', String(query.userId))
  if (query.targetUserId !== undefined) params.set('target_user_id', String(query.targetUserId))
  if (query.beforeId) params.set('before_id', String(query.beforeId))
  if (query.limit !== undefined) params.set('limit', String(query.limit))
  setOrganization(params, query.organizationId)
  return params
}

/** Names the organization the platform owner is looking at; with none, the
 * API answers for all of them. */
function setOrganization(params: URLSearchParams, organizationId: number | null | undefined) {
  if (organizationId != null) params.set('organization_id', String(organizationId))
}

function withQuery(path: string, params: URLSearchParams): string {
  const query = params.toString()
  return query ? `${path}?${query}` : path
}

export function fetchSecurityEvents(
  query: SecurityEventQuery,
  signal?: AbortSignal,
): Promise<Page<SecurityEvent>> {
  const params = logParams(query)
  for (const type of query.eventType ?? []) params.append('event_type', type)
  for (const severity of query.severity ?? []) params.append('severity', severity)
  return apiRequest<Page<SecurityEvent>>(withQuery('/security/events', params), { signal })
}

export function fetchAuditLogs(
  query: AuditLogQuery,
  signal?: AbortSignal,
): Promise<Page<AuditLog>> {
  const params = logParams(query)
  for (const type of query.eventType ?? []) params.append('event_type', type)
  return apiRequest<Page<AuditLog>>(withQuery('/admin/audit-logs', params), { signal })
}

export interface SeverityCounts {
  info: number
  warn: number
  incident: number
}

/** Organization-wide aggregates, measured back from `generated_at` on the
 * database clock. Reading them is not audited: they hold counts, not records. */
/** The events of one window, from `start` to the next window's start. */
export interface SeverityBucket {
  start: string
  counts: SeverityCounts
}

export interface TechniqueCount {
  technique: string
  alerts: number
  // The event types that stand for the technique, to open them in the log.
  event_types: SecurityEventType[]
}

// calm: nothing raised in 24 hours; warn: a detection alert; incident: an
// incident.
export type ThreatLevel = 'calm' | 'warn' | 'incident'

export interface SecuritySummary {
  generated_at: string
  last_24h: SeverityCounts
  last_7d: SeverityCounts
  failed_logins_24h: number
  // Emails whose logins brute-force protection blocks right now.
  locked_logins: number
  // The addresses with the most failed logins in the last 24 hours, at most 5.
  top_failed_login_sources: { ip_address: string; failed_logins: number }[]
  users_total: number
  users_inactive: number
  // Accounts an operator has locked, whose lock has not expired.
  accounts_locked: number
  threat_level: ThreatLevel
  // Its technique and time only: the summary holds counts, not records.
  latest_detection: { technique: string; created_at: string } | null
  // 24 windows of an hour and 7 of a day, oldest first, ending now.
  hourly: SeverityBucket[]
  daily: SeverityBucket[]
  // Alerts per technique over 7 days, the most frequent first.
  techniques_7d: TechniqueCount[]
  // Every organization and the platform, the worst first; only in the
  // owner's summary of the whole platform, null otherwise.
  organizations: OrganizationLevel[] | null
}

/** One organization's last 24 hours, for the owner's overview. `id`, `name`
 * and `slug` are null for the platform's own records. */
export interface OrganizationLevel {
  id: number | null
  name: string | null
  slug: string | null
  suspended: boolean
  threat_level: ThreatLevel
  last_24h: SeverityCounts
}

export function fetchSecuritySummary(
  organizationId: number | null,
  signal?: AbortSignal,
): Promise<SecuritySummary> {
  const params = new URLSearchParams()
  setOrganization(params, organizationId)
  return apiRequest<SecuritySummary>(withQuery('/security/summary', params), { signal })
}

// Account states the user list filters by. The API filters `is_active` and
// `locked` separately; "active" means neither deactivated nor locked.
export const ACCOUNT_STATES = ['active', 'locked', 'inactive'] as const
export type AccountState = (typeof ACCOUNT_STATES)[number]

export interface UserQuery {
  // A substring of the username or email.
  search?: string
  roles?: readonly Role[]
  state?: AccountState
  beforeId?: number | null
  organizationId?: number | null
}

export function fetchUsers(query: UserQuery, signal?: AbortSignal): Promise<Page<User>> {
  const params = new URLSearchParams()
  if (query.search) params.set('q', query.search)
  for (const role of query.roles ?? []) params.append('role', role)
  if (query.state === 'active') {
    params.set('is_active', 'true')
    params.set('locked', 'false')
  } else if (query.state === 'locked') {
    params.set('locked', 'true')
  } else if (query.state === 'inactive') {
    params.set('is_active', 'false')
  }
  if (query.beforeId) params.set('before_id', String(query.beforeId))
  setOrganization(params, query.organizationId)
  return apiRequest<Page<User>>(withQuery('/admin/users', params), { signal })
}

export function fetchUser(userId: number, signal?: AbortSignal): Promise<User> {
  return apiRequest<User>(`/admin/users/${userId}`, { signal })
}

/** The security events about one account, the set its owner sees, with the
 * operator details. */
export function fetchUserActivity(
  userId: number,
  beforeId: number | null,
  signal?: AbortSignal,
): Promise<Page<SecurityEvent>> {
  const params = new URLSearchParams()
  if (beforeId) params.set('before_id', String(beforeId))
  return apiRequest<Page<SecurityEvent>>(withQuery(`/admin/users/${userId}/activity`, params), {
    signal,
  })
}

// The roles an owner can assign; nobody is promoted to owner.
export const ASSIGNABLE_ROLES = ['user', 'security_analyst', 'admin'] as const satisfies readonly Role[]
export type AssignableRole = (typeof ASSIGNABLE_ROLES)[number]

export function changeUserRole(userId: number, role: AssignableRole): Promise<User> {
  return apiRequest<User>(`/admin/users/${userId}/role`, { method: 'PATCH', body: { role } })
}

export function changeUserStatus(userId: number, isActive: boolean): Promise<User> {
  return apiRequest<User>(`/admin/users/${userId}/status`, {
    method: 'PATCH',
    body: { is_active: isActive },
  })
}

/** Signs the user out everywhere; `reason` goes to the logs. */
export function revokeUserSessions(
  userId: number,
  reason: string,
): Promise<{ revoked_sessions: number }> {
  return apiRequest<{ revoked_sessions: number }>(`/admin/users/${userId}/revoke-sessions`, {
    method: 'POST',
    body: { reason },
  })
}

// The lock lengths offered, in hours; the API accepts 1 to 168.
export const LOCK_DURATIONS = [1, 24, 168] as const
export type LockDuration = (typeof LOCK_DURATIONS)[number]

/** Refuses the user's logins for `durationHours` and closes their sessions. */
export function lockUser(userId: number, durationHours: LockDuration, reason: string): Promise<User> {
  return apiRequest<User>(`/admin/users/${userId}/lock`, {
    method: 'POST',
    body: { duration_hours: durationHours, reason },
  })
}

export function unlockUser(userId: number): Promise<User> {
  return apiRequest<User>(`/admin/users/${userId}/unlock`, { method: 'POST' })
}

/** A new password reset link's token, which exists only in this answer. */
export interface CreatedPasswordReset {
  prefix: string
  expires_at: string
  token: string
}

export function createPasswordReset(userId: number, reason: string): Promise<CreatedPasswordReset> {
  return apiRequest<CreatedPasswordReset>(`/admin/users/${userId}/password-reset`, {
    method: 'POST',
    body: { reason },
  })
}

/** Removes the account's second factor and closes its sessions. */
export function resetMfa(userId: number, reason: string): Promise<{ revoked_sessions: number }> {
  return apiRequest<{ revoked_sessions: number }>(`/admin/users/${userId}/mfa-reset`, {
    method: 'POST',
    body: { reason },
  })
}

/** A key another system sends events with. Only its prefix is ever shown
 * again; the full key exists once, in the answer that created it. */
export interface ApiKey {
  id: number
  prefix: string
  name: string
  // Stamped on every event the key sends, e.g. "vpn".
  source: string
  // Every event the key sends belongs to it.
  organization_id: number
  created_by_id: number
  created_at: string
  expires_at: string
  revoked_at: string | null
  last_used_at: string | null
}

export interface CreatedApiKey {
  api_key: ApiKey
  key: string
}

// Every key expires; these are the lifetimes the API accepts, in days.
export const KEY_LIFETIMES = [30, 90, 365] as const
export type KeyLifetime = (typeof KEY_LIFETIMES)[number]

export interface NewApiKey {
  name: string
  source: string
  expiresInDays: KeyLifetime
  organizationId: number
}

/** Every key, newest first. Listing them is audited. */
export function fetchApiKeys(organizationId: number | null, signal?: AbortSignal): Promise<ApiKey[]> {
  const params = new URLSearchParams()
  setOrganization(params, organizationId)
  return apiRequest<ApiKey[]>(withQuery('/admin/api-keys', params), { signal })
}

export function createApiKey(input: NewApiKey): Promise<CreatedApiKey> {
  return apiRequest<CreatedApiKey>('/admin/api-keys', {
    method: 'POST',
    body: {
      name: input.name,
      source: input.source,
      expires_in_days: input.expiresInDays,
      organization_id: input.organizationId,
    },
  })
}

export function revokeApiKey(keyId: number): Promise<ApiKey> {
  return apiRequest<ApiKey>(`/admin/api-keys/${keyId}/revoke`, { method: 'POST' })
}

export interface Invitation {
  id: number
  prefix: string
  email: string
  role: Role
  organization_id: number
  created_by_id: number
  created_at: string
  expires_at: string
  accepted_at: string | null
  accepted_user_id: number | null
  revoked_at: string | null
}

export interface CreatedInvitation {
  invitation: Invitation
  token: string
}

export interface NewInvitation {
  email: string
  // The owner is created once, from the command line, never invited.
  role: AssignableRole
  // Named by the owner only; an admin invites into their own organization.
  organization_id?: number
}

/** Every invitation, newest first. Listing them is audited. */
export function fetchInvitations(
  organizationId: number | null,
  signal?: AbortSignal,
): Promise<Invitation[]> {
  const params = new URLSearchParams()
  setOrganization(params, organizationId)
  return apiRequest<Invitation[]>(withQuery('/admin/invitations', params), { signal })
}

export function createInvitation(input: NewInvitation): Promise<CreatedInvitation> {
  return apiRequest<CreatedInvitation>('/admin/invitations', { method: 'POST', body: input })
}

export function revokeInvitation(invitationId: number): Promise<Invitation> {
  return apiRequest<Invitation>(`/admin/invitations/${invitationId}/revoke`, { method: 'POST' })
}

/** A tenant of the platform, which only the platform owner manages. */
export interface Organization {
  id: number
  name: string
  slug: string
  created_at: string
  suspended_at: string | null
  members: number
}

/** Every organization, for the platform owner. Listing them is audited. */
export function fetchOrganizations(signal?: AbortSignal): Promise<Organization[]> {
  return apiRequest<Organization[]>('/admin/organizations', { signal })
}

export interface NewOrganization {
  name: string
  // Lowercase letters, digits and inner hyphens; it never changes.
  slug: string
}

export function createOrganization(input: NewOrganization): Promise<Organization> {
  return apiRequest<Organization>('/admin/organizations', { method: 'POST', body: input })
}

export function renameOrganization(input: { id: number; name: string }): Promise<Organization> {
  return apiRequest<Organization>(`/admin/organizations/${input.id}`, {
    method: 'PATCH',
    body: { name: input.name },
  })
}

/** Closes every member's session and refuses their sign-ins and the
 * organization's API keys until it is reactivated. Its data stays. */
export function suspendOrganization(organizationId: number): Promise<Organization> {
  return apiRequest<Organization>(`/admin/organizations/${organizationId}/suspend`, {
    method: 'POST',
  })
}

export function reactivateOrganization(organizationId: number): Promise<Organization> {
  return apiRequest<Organization>(`/admin/organizations/${organizationId}/reactivate`, {
    method: 'POST',
  })
}
