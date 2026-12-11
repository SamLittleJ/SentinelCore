import { useMutation, useQuery } from '@tanstack/react-query'
import { useEffect, useId, useState, type FormEvent } from 'react'
import { useTranslation } from 'react-i18next'
import { useLocation, useNavigate } from 'react-router'

import { PublicShell } from '@/components/layout/PublicShell'
import { Alert, AlertDescription } from '@/components/ui/alert'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Skeleton } from '@/components/ui/skeleton'
import {
  acceptPasswordReset,
  type PasswordResetPreview,
  previewPasswordReset,
  validNewPassword,
} from '@/features/auth/api'
import { tokenFromHash } from '@/features/auth/invitation-link'
import { ApiError } from '@/lib/api'
import { useFormatters } from '@/lib/format'
import type { LoginState } from '@/pages/LoginPage'

function isNotValid(error: unknown): boolean {
  return error instanceof ApiError && error.status === 404
}

/** Where someone who forgot their password picks a new one, from the link an
 * operator gave them. As for invitations, the token comes from the link's
 * fragment, which is read once and then cleared from the address bar. */
export function ResetPasswordPage() {
  const { t } = useTranslation()
  const location = useLocation()
  const navigate = useNavigate()
  const [token] = useState(() => tokenFromHash(location.hash))

  useEffect(() => {
    if (location.hash !== '') {
      void navigate({ pathname: location.pathname, search: location.search }, { replace: true })
    }
  }, [location.hash, location.pathname, location.search, navigate])

  const preview = useQuery({
    // Not keyed by the token, and dropped when the page closes.
    queryKey: ['password-reset-preview'],
    queryFn: ({ signal }) => previewPasswordReset(token ?? '', signal),
    enabled: token !== null,
    gcTime: 0,
    staleTime: Infinity,
    retry: false,
    refetchOnWindowFocus: false,
  })

  const notValid = (
    <Alert variant="destructive" role="alert">
      <AlertDescription>{t('resetPassword.notValid')}</AlertDescription>
    </Alert>
  )

  return (
    <PublicShell title={t('resetPassword.title')} subtitle={t('resetPassword.subtitle')}>
      {token === null ? (
        notValid
      ) : preview.isPending ? (
        <div role="status" aria-label={t('app.loading')} className="flex flex-col gap-3">
          <Skeleton className="h-12 w-full" />
          <Skeleton className="h-9 w-full" />
          <Skeleton className="h-9 w-full" />
        </div>
      ) : preview.isError ? (
        isNotValid(preview.error) ? (
          notValid
        ) : (
          <div className="flex flex-col gap-3">
            <Alert variant="destructive" role="alert">
              <AlertDescription>{t('resetPassword.errors.network')}</AlertDescription>
            </Alert>
            <Button variant="outline" className="w-fit" onClick={() => void preview.refetch()}>
              {t('resetPassword.retry')}
            </Button>
          </div>
        )
      ) : (
        <ResetForm
          token={token}
          reset={preview.data}
          onDone={() =>
            void navigate('/login', {
              replace: true,
              state: { registeredEmail: preview.data.email, passwordReset: true } satisfies LoginState,
            })
          }
        />
      )}
    </PublicShell>
  )
}

function ResetForm({
  token,
  reset,
  onDone,
}: {
  token: string
  reset: PasswordResetPreview
  onDone: () => void
}) {
  const { t } = useTranslation()
  const format = useFormatters()
  const passwordId = useId()
  const passwordHelpId = useId()
  const repeatId = useId()
  const repeatHelpId = useId()
  const [password, setPassword] = useState('')
  const [repeat, setRepeat] = useState('')
  const accept = useMutation({ mutationFn: acceptPasswordReset, gcTime: 0 })

  const passwordOk = validNewPassword(password)
  const repeatOk = repeat === password
  const passwordError = password !== '' && !passwordOk
  const repeatError = repeat !== '' && !repeatOk

  const handleSubmit = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    accept.mutate({ token, password }, { onSuccess: onDone })
  }

  if (accept.isError && isNotValid(accept.error)) {
    return (
      <Alert variant="destructive" role="alert">
        <AlertDescription>{t('resetPassword.notValid')}</AlertDescription>
      </Alert>
    )
  }

  const error = !accept.isError
    ? null
    : accept.error instanceof ApiError && accept.error.status === 422
      ? t('resetPassword.errors.validation')
      : t('resetPassword.errors.network')

  return (
    <form className="flex flex-col gap-4" onSubmit={handleSubmit} noValidate>
      <dl className="grid grid-cols-[auto_1fr] gap-x-4 gap-y-1.5 text-sm">
        <dt className="text-muted-foreground">{t('resetPassword.email')}</dt>
        <dd className="break-all">{reset.email}</dd>
        <dt className="text-muted-foreground">{t('resetPassword.expires')}</dt>
        <dd>
          <time dateTime={reset.expires_at} title={format.dateTime(reset.expires_at)}>
            {format.relative(reset.expires_at)}
          </time>
        </dd>
      </dl>

      {error && (
        <Alert variant="destructive" role="alert">
          <AlertDescription>{error}</AlertDescription>
        </Alert>
      )}

      {/* Lets a password manager file the new password under the email. */}
      <input type="text" autoComplete="username" value={reset.email} readOnly hidden tabIndex={-1} />

      <div className="flex flex-col gap-2">
        <Label htmlFor={passwordId}>{t('resetPassword.password')}</Label>
        <Input
          id={passwordId}
          type="password"
          autoComplete="new-password"
          required
          value={password}
          onChange={(event) => setPassword(event.target.value)}
          aria-invalid={passwordError}
          aria-describedby={passwordHelpId}
          autoFocus
        />
        <p
          id={passwordHelpId}
          className={passwordError ? 'text-xs text-destructive' : 'text-xs text-muted-foreground'}
        >
          {t('invite.passwordHelp')}
        </p>
      </div>

      <div className="flex flex-col gap-2">
        <Label htmlFor={repeatId}>{t('resetPassword.repeat')}</Label>
        <Input
          id={repeatId}
          type="password"
          autoComplete="new-password"
          required
          value={repeat}
          onChange={(event) => setRepeat(event.target.value)}
          aria-invalid={repeatError}
          aria-describedby={repeatError ? repeatHelpId : undefined}
        />
        {repeatError && (
          <p id={repeatHelpId} className="text-xs text-destructive">
            {t('invite.repeatMismatch')}
          </p>
        )}
      </div>

      <Button type="submit" disabled={!passwordOk || !repeatOk || accept.isPending} className="mt-2">
        {accept.isPending ? t('resetPassword.submitting') : t('resetPassword.submit')}
      </Button>
    </form>
  )
}
