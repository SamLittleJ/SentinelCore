import { useState, type FormEvent } from 'react'
import type { TFunction } from 'i18next'
import { useTranslation } from 'react-i18next'
import { Navigate, useLocation, useNavigate, useSearchParams } from 'react-router'

import { PublicShell } from '@/components/layout/PublicShell'
import { Alert, AlertDescription } from '@/components/ui/alert'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { isAccountLockedError } from '@/features/auth/api'
import { useAnswerMfa, useCurrentUser, useLogIn } from '@/features/auth/hooks'
import type { MfaChallenge } from '@/features/auth/mfa'
import { AuthenticatorSetup, MfaCodeField, RecoveryCodes } from '@/features/auth/MfaParts'
import { safeNextPath } from '@/features/auth/redirect'
import { ApiError } from '@/lib/api'

function loginErrorMessage(error: unknown, t: TFunction): string {
  if (!(error instanceof ApiError)) {
    return t('login.errors.network')
  }
  switch (error.status) {
    case 401:
      return t('login.errors.invalid')
    case 403:
      return isAccountLockedError(error) ? t('login.errors.accountLocked') : t('login.errors.inactive')
    case 422:
      return t('login.errors.validation')
    case 429: {
      const minutes = Math.max(1, Math.ceil((error.retryAfterSeconds ?? 60) / 60))
      return t('login.errors.locked', { count: minutes })
    }
    default:
      return t('login.errors.network')
  }
}

/** Router state left by the invitation page, so the new account's email
 * never goes through the address. */
export interface LoginState {
  registeredEmail?: string
  // Set after a reset link was used: the account exists, its password is new.
  passwordReset?: boolean
}

export function LoginPage() {
  const { t } = useTranslation()
  const navigate = useNavigate()
  const location = useLocation()
  const [params] = useSearchParams()
  const next = safeNextPath(params.get('next'))
  const currentUser = useCurrentUser()
  const logIn = useLogIn()
  const state = location.state as LoginState | null
  const registeredEmail = state?.registeredEmail
  const [email, setEmail] = useState(registeredEmail ?? '')
  const [password, setPassword] = useState('')
  const [challenge, setChallenge] = useState<MfaChallenge | null>(null)
  const [expired, setExpired] = useState(false)

  const enter = () => void navigate(next, { replace: true })

  // Before the check below: the session is open by the time the recovery
  // codes show, and they must stay until the person has saved them.
  if (challenge !== null) {
    return (
      <SecondStep
        challenge={challenge}
        onSignedIn={enter}
        onRestart={(because) => {
          setChallenge(null)
          setPassword('')
          setExpired(because === 'expired')
          logIn.reset()
        }}
      />
    )
  }

  if (currentUser.isSuccess) {
    return <Navigate to={next} replace />
  }

  const handleSubmit = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    setExpired(false)
    logIn.mutate(
      { email, password },
      {
        onSuccess: (answer) => {
          if (answer === undefined) enter()
          else setChallenge(answer)
        },
      },
    )
  }

  const reason = params.get('reason')
  const error = logIn.isError
    ? loginErrorMessage(logIn.error, t)
    : expired
      ? t('mfa.errors.expired')
      : reason === 'inactive'
        ? t('login.errors.inactive')
        : reason === 'locked'
          ? t('login.errors.accountLocked')
          : null

  return (
    <PublicShell title={t('login.title')} subtitle={t('login.subtitle')}>
      <form className="flex flex-col gap-4" onSubmit={handleSubmit} noValidate>
        {error ? (
          <Alert variant="destructive" role="alert">
            <AlertDescription>{error}</AlertDescription>
          </Alert>
        ) : (
          registeredEmail && (
            <Alert role="status">
              <AlertDescription>
                {state?.passwordReset ? t('login.passwordReset') : t('login.registered')}
              </AlertDescription>
            </Alert>
          )
        )}

        <div className="flex flex-col gap-2">
          <Label htmlFor="login-email">{t('login.email')}</Label>
          <Input
            id="login-email"
            type="email"
            autoComplete="username"
            required
            value={email}
            onChange={(event) => setEmail(event.target.value)}
          />
        </div>

        <div className="flex flex-col gap-2">
          <Label htmlFor="login-password">{t('login.password')}</Label>
          <Input
            id="login-password"
            type="password"
            autoComplete="current-password"
            required
            value={password}
            onChange={(event) => setPassword(event.target.value)}
            // The new account's email is filled in; its password is next.
            autoFocus={registeredEmail !== undefined}
          />
        </div>

        <Button type="submit" disabled={logIn.isPending} className="mt-2">
          {logIn.isPending ? t('login.submitting') : t('login.submit')}
        </Button>
      </form>
    </PublicShell>
  )
}

function secondStepErrorMessage(error: unknown, t: TFunction): string {
  if (error instanceof ApiError && (error.status === 401 || error.status === 422)) {
    return t('mfa.errors.wrongCode')
  }
  return loginErrorMessage(error, t)
}

/** The code after the password; the first time for a role that needs it,
 * the authenticator app is set up here too. */
function SecondStep({
  challenge,
  onSignedIn,
  onRestart,
}: {
  challenge: MfaChallenge
  onSignedIn: () => void
  onRestart: (because: 'expired' | 'back') => void
}) {
  const { t } = useTranslation()
  const [code, setCode] = useState('')
  const answer = useAnswerMfa()
  const recoveryCodes = answer.data?.recovery_codes

  if (recoveryCodes) {
    return (
      <PublicShell title={t('mfa.recoveryTitle')} subtitle={t('mfa.recoverySubtitle')}>
        <RecoveryCodes codes={recoveryCodes} onDone={onSignedIn} />
      </PublicShell>
    )
  }

  const handleSubmit = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    answer.mutate(
      { challenge_token: challenge.challenge_token, code },
      {
        onSuccess: ({ recovery_codes }) => {
          if (recovery_codes === null) onSignedIn()
        },
        onError: (error) => {
          setCode('')
          if (error instanceof ApiError && error.status === 404) onRestart('expired')
        },
      },
    )
  }

  return (
    <PublicShell
      title={challenge.setup ? t('mfa.setUpTitle') : t('mfa.title')}
      subtitle={challenge.setup ? t('mfa.setUpSubtitle') : t('mfa.signInSubtitle')}
    >
      <form className="flex flex-col gap-4" onSubmit={handleSubmit} noValidate>
        {answer.isError && (
          <Alert variant="destructive" role="alert">
            <AlertDescription>{secondStepErrorMessage(answer.error, t)}</AlertDescription>
          </Alert>
        )}
        {challenge.setup && <AuthenticatorSetup setup={challenge.setup} />}
        <MfaCodeField
          value={code}
          onChange={setCode}
          withRecovery={challenge.setup === null}
          autoFocus
        />
        <Button type="submit" disabled={code.trim() === '' || answer.isPending} className="mt-2">
          {answer.isPending ? t('login.submitting') : t('login.submit')}
        </Button>
        <Button type="button" variant="outline" onClick={() => onRestart('back')}>
          {t('mfa.back')}
        </Button>
      </form>
    </PublicShell>
  )
}
