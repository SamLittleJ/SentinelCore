import { useMutation, useQueryClient } from '@tanstack/react-query'
import type { TFunction } from 'i18next'
import { useId, useState, type FormEvent } from 'react'
import { useTranslation } from 'react-i18next'

import { Alert, AlertDescription } from '@/components/ui/alert'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { PASSWORD_MAX, validNewPassword } from '@/features/auth/api'
import { ApiError } from '@/lib/api'

import { changeMyPassword } from './api'
import { sessionsKey } from './hooks'

/** Change your own password with the current one. The API closes every
 * other session and counts a wrong current password as a failed sign-in. */
export function PasswordSection() {
  const { t } = useTranslation()
  const queryClient = useQueryClient()
  const titleId = useId()
  const currentId = useId()
  const nextId = useId()
  const nextHelpId = useId()
  const repeatId = useId()
  const repeatHelpId = useId()
  const [current, setCurrent] = useState('')
  const [next, setNext] = useState('')
  const [repeat, setRepeat] = useState('')
  const change = useMutation({
    mutationFn: changeMyPassword,
    // Passwords stay out of the cache.
    gcTime: 0,
    onSuccess: () => {
      setCurrent('')
      setNext('')
      setRepeat('')
      void queryClient.invalidateQueries({ queryKey: sessionsKey })
    },
  })

  const nextOk = validNewPassword(next) && next !== current
  const repeatOk = repeat === next
  const nextError = next !== '' && !nextOk
  const repeatError = repeat !== '' && !repeatOk

  const handleSubmit = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    change.mutate({ current_password: current, new_password: next })
  }

  const error = change.isError ? errorText(change.error, t) : null

  return (
    <section aria-labelledby={titleId} className="flex flex-col gap-3">
      <div className="flex flex-col gap-1">
        <h2 id={titleId} className="text-base font-semibold">
          {t('password.title')}
        </h2>
        <p className="max-w-prose text-sm text-muted-foreground">{t('password.help')}</p>
      </div>

      <form className="flex max-w-sm flex-col gap-4" onSubmit={handleSubmit} noValidate>
        {error && (
          <Alert variant="destructive" role="alert">
            <AlertDescription>{error}</AlertDescription>
          </Alert>
        )}
        {change.isSuccess && (
          <Alert role="status">
            <AlertDescription>
              {t('password.done', { count: change.data.revoked_sessions })}
            </AlertDescription>
          </Alert>
        )}

        <div className="flex flex-col gap-2">
          <Label htmlFor={currentId}>{t('password.current')}</Label>
          <Input
            id={currentId}
            type="password"
            autoComplete="current-password"
            required
            maxLength={PASSWORD_MAX}
            value={current}
            onChange={(event) => setCurrent(event.target.value)}
          />
        </div>

        <div className="flex flex-col gap-2">
          <Label htmlFor={nextId}>{t('password.new')}</Label>
          <Input
            id={nextId}
            type="password"
            autoComplete="new-password"
            required
            value={next}
            onChange={(event) => setNext(event.target.value)}
            aria-invalid={nextError}
            aria-describedby={nextHelpId}
          />
          <p
            id={nextHelpId}
            className={nextError ? 'text-xs text-destructive' : 'text-xs text-muted-foreground'}
          >
            {t('password.newHelp')}
          </p>
        </div>

        <div className="flex flex-col gap-2">
          <Label htmlFor={repeatId}>{t('password.repeat')}</Label>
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

        <Button
          type="submit"
          className="w-fit"
          disabled={current === '' || !nextOk || !repeatOk || change.isPending}
        >
          {change.isPending ? t('password.submitting') : t('password.submit')}
        </Button>
      </form>
    </section>
  )
}

function errorText(error: unknown, t: TFunction): string {
  if (!(error instanceof ApiError)) return t('password.errors.network')
  switch (error.status) {
    // The form already refuses a new password equal to the current one.
    case 400:
      return t('password.errors.wrongCurrent')
    case 422:
      return t('password.errors.validation')
    case 429: {
      const minutes = Math.max(1, Math.ceil((error.retryAfterSeconds ?? 60) / 60))
      return t('password.errors.locked', { count: minutes })
    }
    default:
      return t('password.errors.network')
  }
}
