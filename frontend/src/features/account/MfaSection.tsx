import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import type { TFunction } from 'i18next'
import { useId, useState, type FormEvent, type ReactNode } from 'react'
import { useTranslation } from 'react-i18next'

import { LoadFailed } from '@/components/LoadFailed'
import { Alert, AlertDescription } from '@/components/ui/alert'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Skeleton } from '@/components/ui/skeleton'
import { PASSWORD_MAX } from '@/features/auth/api'
import {
  confirmMyMfa,
  disableMyMfa,
  fetchMyMfa,
  type MfaChallenge,
  replaceMyRecoveryCodes,
  startMyMfa,
} from '@/features/auth/mfa'
import { AuthenticatorSetup, MfaCodeField, RecoveryCodes } from '@/features/auth/MfaParts'
import { ApiError } from '@/lib/api'

const mfaKey = ['account', 'mfa'] as const
// Under this many recovery codes left, the page suggests new ones.
const FEW_CODES = 3

type Step =
  | { name: 'idle'; done?: string }
  | { name: 'password' }
  | { name: 'scan'; challenge: MfaChallenge }
  | { name: 'codes'; codes: string[] }
  | { name: 'regenerate' }
  | { name: 'disable' }

/** The second factor of your own account: set it up, replace the recovery
 * codes, or turn it off where the role allows it. */
export function MfaSection() {
  const { t } = useTranslation()
  const titleId = useId()
  const queryClient = useQueryClient()
  const status = useQuery({ queryKey: mfaKey, queryFn: ({ signal }) => fetchMyMfa(signal) })
  // Secrets and codes stay in this state, never in the cache.
  const [step, setStep] = useState<Step>({ name: 'idle' })
  const reload = () => void queryClient.invalidateQueries({ queryKey: mfaKey })
  const cancel = () => setStep({ name: 'idle' })

  const body = (): ReactNode => {
    if (step.name === 'codes') {
      return <RecoveryCodes codes={step.codes} onDone={cancel} />
    }
    if (step.name === 'password') {
      return (
        <FactorForm
          key="password"
          asks="password"
          submit={t('mfa.continue')}
          wrong={t('password.errors.wrongCurrent')}
          send={({ password }) => startMyMfa(password)}
          onDone={(challenge) => setStep({ name: 'scan', challenge })}
          onCancel={cancel}
        />
      )
    }
    if (step.name === 'scan') {
      const { challenge } = step
      return (
        <FactorForm
          key="scan"
          asks="code"
          submit={t('mfa.turnOn')}
          wrong={t('mfa.errors.wrongCode')}
          send={({ code }) =>
            confirmMyMfa({ challenge_token: challenge.challenge_token, code })
          }
          onDone={({ recovery_codes }) => {
            reload()
            setStep({ name: 'codes', codes: recovery_codes })
          }}
          onCancel={cancel}
        >
          {challenge.setup && <AuthenticatorSetup setup={challenge.setup} />}
        </FactorForm>
      )
    }
    if (step.name === 'regenerate') {
      return (
        <FactorForm
          key="regenerate"
          asks="both"
          submit={t('mfa.regenerate')}
          wrong={t('mfa.errors.wrongFactors')}
          send={({ password, code }) =>
            replaceMyRecoveryCodes({ current_password: password, code })
          }
          onDone={({ recovery_codes }) => {
            reload()
            setStep({ name: 'codes', codes: recovery_codes })
          }}
          onCancel={cancel}
        >
          <p className="text-sm text-muted-foreground">{t('mfa.regenerateHelp')}</p>
        </FactorForm>
      )
    }
    if (step.name === 'disable') {
      return (
        <FactorForm
          key="disable"
          asks="both"
          destructive
          submit={t('mfa.turnOff')}
          wrong={t('mfa.errors.wrongFactors')}
          send={({ password, code }) => disableMyMfa({ current_password: password, code })}
          onDone={() => {
            reload()
            setStep({ name: 'idle', done: t('mfa.turnedOff') })
          }}
          onCancel={cancel}
        >
          <p className="text-sm text-muted-foreground">{t('mfa.turnOffHelp')}</p>
        </FactorForm>
      )
    }

    if (status.isPending) {
      return (
        <div role="status" aria-label={t('app.loading')}>
          <Skeleton className="h-9 w-56" />
        </div>
      )
    }
    if (status.isError) return <LoadFailed onRetry={() => status.refetch()} />
    const { enabled, required, recovery_codes_left: left } = status.data
    return (
      <div className="flex flex-col gap-3">
        {step.done && (
          <Alert role="status">
            <AlertDescription>{step.done}</AlertDescription>
          </Alert>
        )}
        {enabled ? (
          <>
            <p className="text-sm">
              {t('mfa.on')} {t('mfa.codesLeft', { count: left })}
            </p>
            {left < FEW_CODES && (
              <Alert role="status">
                <AlertDescription>{t('mfa.fewCodes')}</AlertDescription>
              </Alert>
            )}
            <div className="flex flex-wrap gap-2">
              <Button variant="outline" onClick={() => setStep({ name: 'regenerate' })}>
                {t('mfa.regenerate')}
              </Button>
              {!required && (
                <Button
                  variant="outline"
                  className="text-destructive hover:text-destructive"
                  onClick={() => setStep({ name: 'disable' })}
                >
                  {t('mfa.turnOff')}
                </Button>
              )}
            </div>
          </>
        ) : (
          <>
            <p className="text-sm">{t('mfa.off')}</p>
            <Button className="w-fit" onClick={() => setStep({ name: 'password' })}>
              {t('mfa.setUp')}
            </Button>
          </>
        )}
      </div>
    )
  }

  return (
    <section aria-labelledby={titleId} className="flex flex-col gap-3">
      <div className="flex flex-col gap-1">
        <h2 id={titleId} className="text-base font-semibold">
          {step.name === 'codes' ? t('mfa.recoveryTitle') : t('mfa.title')}
        </h2>
        {step.name !== 'codes' && (
          <p className="max-w-prose text-sm text-muted-foreground">{t('mfa.help')}</p>
        )}
      </div>
      {body()}
    </section>
  )
}

interface FactorFormProps<Result> {
  asks: 'password' | 'code' | 'both'
  submit: string
  // What a 400 means here.
  wrong: string
  destructive?: boolean
  send: (factors: { password: string; code: string }) => Promise<Result>
  onDone: (result: Result) => void
  onCancel: () => void
  children?: ReactNode
}

function FactorForm<Result>({
  asks,
  submit,
  wrong,
  destructive = false,
  send,
  onDone,
  onCancel,
  children,
}: FactorFormProps<Result>) {
  const { t } = useTranslation()
  const passwordId = useId()
  const [password, setPassword] = useState('')
  const [code, setCode] = useState('')
  const request = useMutation({
    mutationFn: send,
    // Secrets stay out of the cache.
    gcTime: 0,
    onSuccess: onDone,
    onError: () => setCode(''),
  })
  const asksPassword = asks !== 'code'
  const asksCode = asks !== 'password'

  const handleSubmit = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    request.mutate({ password, code })
  }

  return (
    <form className="flex max-w-sm flex-col gap-4" onSubmit={handleSubmit} noValidate>
      {request.isError && (
        <Alert variant="destructive" role="alert">
          <AlertDescription>{errorText(request.error, wrong, t)}</AlertDescription>
        </Alert>
      )}
      {children}
      {asksPassword && (
        <div className="flex flex-col gap-2">
          <Label htmlFor={passwordId}>{t('password.current')}</Label>
          <Input
            id={passwordId}
            type="password"
            autoComplete="current-password"
            required
            maxLength={PASSWORD_MAX}
            value={password}
            onChange={(event) => setPassword(event.target.value)}
            autoFocus
          />
        </div>
      )}
      {asksCode && (
        <MfaCodeField
          value={code}
          onChange={setCode}
          withRecovery={asksPassword}
          autoFocus={!asksPassword}
        />
      )}
      <div className="flex flex-wrap gap-2">
        <Button
          type="submit"
          variant={destructive ? 'destructive' : 'default'}
          disabled={
            (asksPassword && password === '') ||
            (asksCode && code.trim() === '') ||
            request.isPending
          }
        >
          {request.isPending ? t('login.submitting') : submit}
        </Button>
        <Button type="button" variant="outline" onClick={onCancel}>
          {t('userDetail.cancel')}
        </Button>
      </div>
    </form>
  )
}

function errorText(error: unknown, wrong: string, t: TFunction): string {
  if (!(error instanceof ApiError)) return t('password.errors.network')
  switch (error.status) {
    case 400:
      return wrong
    case 404:
      return t('mfa.errors.expired')
    case 409:
      return t('mfa.errors.changed')
    case 422:
      return t('mfa.errors.wrongCode')
    case 429: {
      const minutes = Math.max(1, Math.ceil((error.retryAfterSeconds ?? 60) / 60))
      return t('password.errors.locked', { count: minutes })
    }
    default:
      return t('password.errors.network')
  }
}
