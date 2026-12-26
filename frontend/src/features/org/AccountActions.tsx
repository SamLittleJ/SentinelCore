import { Copy } from 'lucide-react'
import { useId, useState, type ReactNode } from 'react'
import { useTranslation } from 'react-i18next'

import { SegmentedControl } from '@/components/SegmentedControl'
import { Button } from '@/components/ui/button'
import { Textarea } from '@/components/ui/textarea'
import type { User } from '@/features/auth/api'
import { passwordResetLink } from '@/features/auth/invitation-link'
import { ApiError } from '@/lib/api'
import { useFormatters } from '@/lib/format'

import { ActionForm, ActionNotice, type Notice } from './ActionForm'
import {
  ASSIGNABLE_ROLES,
  type AssignableRole,
  changeUserRole,
  changeUserStatus,
  LOCK_DURATIONS,
  type LockDuration,
  lockUser,
  unlockUser,
} from './api'
import {
  useAccountChange,
  useCreatePasswordReset,
  useResetMfa,
  useRevokeUserSessions,
} from './hooks'
import { accountActions } from './permissions'

type ActionName =
  | 'revokeSessions'
  | 'lock'
  | 'unlock'
  | 'deactivate'
  | 'activate'
  | 'changeRole'
  | 'resetPassword'
  | 'resetMfa'

// The API's bounds for a containment reason, after trimming.
const REASON_MIN = 3
const REASON_MAX = 500

/**
 * The actions the signed-in operator may take on `account`. Each opens a
 * form in the page that names its effect and asks for confirmation; the
 * containment actions also ask for a reason.
 */
export function AccountActions({ actor, account }: { actor: User; account: User }) {
  const { t } = useTranslation()
  const format = useFormatters()
  const { actions, restriction } = accountActions(actor, account)
  const [open, setOpen] = useState<ActionName | null>(null)
  const [notice, setNotice] = useState<Notice | null>(null)
  // The new reset link, shown this once; kept in the page's state only.
  const [resetLink, setResetLink] = useState<{ link: string; expiresAt: string } | null>(null)

  const revoke = useRevokeUserSessions(account.id)
  const lock = useAccountChange(account.id, (input: { hours: LockDuration; reason: string }) =>
    lockUser(account.id, input.hours, input.reason),
  )
  const unlock = useAccountChange(account.id, () => unlockUser(account.id))
  const status = useAccountChange(account.id, (isActive: boolean) =>
    changeUserStatus(account.id, isActive),
  )
  const role = useAccountChange(account.id, (next: AssignableRole) =>
    changeUserRole(account.id, next),
  )
  const reset = useCreatePasswordReset(account.id)
  const mfa = useResetMfa(account.id)
  const pending = [revoke, lock, unlock, status, role, reset, mfa].some(
    (mutation) => mutation.isPending,
  )

  if (restriction) {
    return (
      <p className="rounded-lg border bg-card px-4 py-3 text-muted-foreground">
        {restriction === 'self' ? t('userDetail.selfNote') : t('userDetail.ownerNote')}
      </p>
    )
  }

  const available: { name: ActionName; label: string }[] = []
  if (actions.revokeSessions) available.push({ name: 'revokeSessions', label: t('userDetail.revokeSessions') })
  if (actions.lock) available.push({ name: 'lock', label: t('userDetail.lock') })
  if (actions.unlock) available.push({ name: 'unlock', label: t('userDetail.unlock') })
  if (actions.changeStatus) {
    available.push(
      account.is_active
        ? { name: 'deactivate', label: t('userDetail.deactivate') }
        : { name: 'activate', label: t('userDetail.activate') },
    )
  }
  if (actions.changeRole) available.push({ name: 'changeRole', label: t('userDetail.changeRole') })
  if (actions.resetPassword) available.push({ name: 'resetPassword', label: t('userDetail.resetPassword') })
  if (actions.resetMfa) available.push({ name: 'resetMfa', label: t('userDetail.resetMfa') })

  const settle = (text: string) => {
    setOpen(null)
    setNotice({ tone: 'ok', text })
  }
  const fail = (error: Error) =>
    setNotice({
      tone: 'error',
      text:
        error instanceof ApiError && error.status === 403
          ? t('userDetail.actionForbidden')
          : t('userDetail.actionFailed'),
    })
  const start = (name: ActionName) => {
    setNotice(null)
    setResetLink(null)
    setOpen(name)
  }
  const cancel = () => setOpen(null)

  const forms: Record<ActionName, () => ReactNode> = {
    revokeSessions: () => (
      <ReasonForm
        title={t('userDetail.revokeSessions')}
        help={t('userDetail.revokeSessionsHelp')}
        pending={pending}
        onCancel={cancel}
        onConfirm={({ reason }) =>
          revoke.mutate(reason, {
            onSuccess: ({ revoked_sessions }) =>
              settle(t('userDetail.sessionsRevoked', { count: revoked_sessions })),
            onError: fail,
          })
        }
      />
    ),
    lock: () => (
      <ReasonForm
        title={t('userDetail.lock')}
        help={t('userDetail.lockHelp')}
        withDuration
        pending={pending}
        onCancel={cancel}
        onConfirm={({ reason, hours }) =>
          lock.mutate(
            { hours, reason },
            {
              onSuccess: (user) =>
                settle(
                  t('userDetail.lockedDone', {
                    time: user.locked_until ? format.dateTime(user.locked_until) : '',
                  }),
                ),
              onError: fail,
            },
          )
        }
      />
    ),
    unlock: () => (
      <ActionForm
        title={t('userDetail.unlock')}
        help={t('userDetail.unlockHelp')}
        pending={pending}
        onCancel={cancel}
        onSubmit={() =>
          unlock.mutate(undefined, {
            onSuccess: () => settle(t('userDetail.unlockedDone')),
            onError: fail,
          })
        }
      />
    ),
    deactivate: () => (
      <ActionForm
        title={t('userDetail.deactivate')}
        help={t('userDetail.deactivateHelp')}
        destructive
        pending={pending}
        onCancel={cancel}
        onSubmit={() =>
          status.mutate(false, {
            onSuccess: () => settle(t('userDetail.deactivatedDone')),
            onError: fail,
          })
        }
      />
    ),
    activate: () => (
      <ActionForm
        title={t('userDetail.activate')}
        help={t('userDetail.activateHelp')}
        pending={pending}
        onCancel={cancel}
        onSubmit={() =>
          status.mutate(true, {
            onSuccess: () => settle(t('userDetail.activatedDone')),
            onError: fail,
          })
        }
      />
    ),
    resetPassword: () => (
      <ReasonForm
        title={t('userDetail.resetPassword')}
        help={t('userDetail.resetPasswordHelp')}
        pending={pending}
        onCancel={cancel}
        onConfirm={({ reason }) =>
          reset.mutate(reason, {
            onSuccess: (created) => {
              setOpen(null)
              setResetLink({ link: passwordResetLink(created.token), expiresAt: created.expires_at })
            },
            onError: fail,
          })
        }
      />
    ),
    resetMfa: () => (
      <ReasonForm
        title={t('userDetail.resetMfa')}
        help={t('userDetail.resetMfaHelp')}
        pending={pending}
        onCancel={cancel}
        onConfirm={({ reason }) =>
          mfa.mutate(reason, {
            onSuccess: () => settle(t('userDetail.mfaResetDone')),
            onError: fail,
          })
        }
      />
    ),
    changeRole: () => (
      <RoleForm
        current={account.role}
        pending={pending}
        onCancel={cancel}
        onConfirm={(next) =>
          role.mutate(next, {
            onSuccess: (user) =>
              settle(t('userDetail.roleChangedDone', { role: t(`roles.${user.role}`) })),
            onError: fail,
          })
        }
      />
    ),
  }

  return (
    <div className="flex flex-col gap-3">
      {resetLink !== null ? (
        <ResetLinkPanel
          email={account.email}
          link={resetLink.link}
          expiresAt={resetLink.expiresAt}
          onDone={() => setResetLink(null)}
        />
      ) : open === null ? (
        <div className="flex flex-wrap gap-2">
          {available.map((action) => (
            <Button
              key={action.name}
              variant="outline"
              // It shuts the person out, so it stands apart from the routine actions.
              className={action.name === 'deactivate' ? 'text-destructive hover:text-destructive' : undefined}
              onClick={() => start(action.name)}
            >
              {action.label}
            </Button>
          ))}
        </div>
      ) : (
        forms[open]()
      )}

      {notice && <ActionNotice notice={notice} />}
    </div>
  )
}

/** A new password reset link, shown this once, to hand over on a channel
 * the operator trusts. */
function ResetLinkPanel({
  email,
  link,
  expiresAt,
  onDone,
}: {
  email: string
  link: string
  expiresAt: string
  onDone: () => void
}) {
  const { t } = useTranslation()
  const format = useFormatters()
  const titleId = useId()
  const [copy, setCopy] = useState<'copied' | 'failed' | null>(null)

  const copyLink = async () => {
    try {
      await navigator.clipboard.writeText(link)
      setCopy('copied')
    } catch {
      setCopy('failed')
    }
  }

  return (
    <section
      aria-labelledby={titleId}
      className="flex flex-col gap-4 rounded-lg border border-sev-ok/40 bg-sev-ok-bg/40 px-4 py-4"
    >
      <div className="flex flex-col gap-1">
        <h3 id={titleId} className="font-medium">
          {t('userDetail.resetLinkCreated', { email })}
        </h3>
        <p className="max-w-prose text-sm text-muted-foreground">
          {t('userDetail.resetLinkHelp', { time: format.dateTime(expiresAt) })}
        </p>
      </div>
      <div className="flex flex-col gap-1.5">
        <span className="text-sm font-medium">{t('userDetail.resetLinkLabel')}</span>
        <code className="rounded-md border bg-background px-3 py-2 font-mono text-xs break-all select-all">
          {link}
        </code>
      </div>
      <div className="flex flex-wrap items-center gap-2">
        <Button variant="outline" onClick={() => void copyLink()}>
          <Copy aria-hidden />
          {t('invitations.copy')}
        </Button>
        <Button onClick={onDone}>{t('invitations.saved')}</Button>
        <span role="status" className="text-sm text-muted-foreground">
          {copy === 'copied'
            ? t('invitations.copied')
            : copy === 'failed'
              ? t('invitations.copyFailed')
              : ''}
        </span>
      </div>
    </section>
  )
}

interface ReasonFormProps {
  title: string
  help: string
  withDuration?: boolean
  pending: boolean
  onCancel: () => void
  onConfirm: (input: { reason: string; hours: LockDuration }) => void
}

function ReasonForm({ title, help, withDuration = false, pending, onCancel, onConfirm }: ReasonFormProps) {
  const { t } = useTranslation()
  const reasonId = useId()
  const helpId = useId()
  const [reason, setReason] = useState('')
  const [hours, setHours] = useState<LockDuration>(24)
  const trimmed = reason.trim()
  const valid = trimmed.length >= REASON_MIN && trimmed.length <= REASON_MAX

  const durationOptions = LOCK_DURATIONS.map((value) => ({
    value: String(value) as `${LockDuration}`,
    label: t(`userDetail.durations.${value}`),
  }))

  return (
    <ActionForm
      title={title}
      help={help}
      destructive
      confirmDisabled={!valid}
      pending={pending}
      onCancel={onCancel}
      onSubmit={() => onConfirm({ reason: trimmed, hours })}
    >
      {withDuration && (
        <SegmentedControl
          label={t('userDetail.duration')}
          options={durationOptions}
          value={String(hours) as `${LockDuration}`}
          onChange={(value) => setHours(Number(value) as LockDuration)}
        />
      )}
      <div className="flex flex-col gap-1.5">
        <label htmlFor={reasonId} className="text-sm font-medium">
          {t('userDetail.reason')}
        </label>
        <Textarea
          id={reasonId}
          value={reason}
          onChange={(event) => setReason(event.target.value)}
          maxLength={REASON_MAX}
          aria-describedby={helpId}
          autoFocus
          className="max-w-xl bg-background"
        />
        <p id={helpId} className="text-xs text-muted-foreground">
          {t('userDetail.reasonHelp')}
        </p>
      </div>
    </ActionForm>
  )
}

function RoleForm({
  current,
  pending,
  onCancel,
  onConfirm,
}: {
  current: string
  pending: boolean
  onCancel: () => void
  onConfirm: (role: AssignableRole) => void
}) {
  const { t } = useTranslation()
  const [role, setRole] = useState<AssignableRole>(
    ASSIGNABLE_ROLES.find((option) => option === current) ?? 'user',
  )

  return (
    <ActionForm
      title={t('userDetail.changeRole')}
      help={t('userDetail.changeRoleHelp')}
      confirmDisabled={role === current}
      pending={pending}
      onCancel={onCancel}
      onSubmit={() => onConfirm(role)}
    >
      <SegmentedControl
        label={t('userDetail.newRole')}
        options={ASSIGNABLE_ROLES.map((option) => ({ value: option, label: t(`roles.${option}`) }))}
        value={role}
        onChange={setRole}
      />
    </ActionForm>
  )
}
