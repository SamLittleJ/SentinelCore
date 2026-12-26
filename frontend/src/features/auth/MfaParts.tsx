import { Copy } from 'lucide-react'
import { create } from 'qrcode'
import { useId, useState } from 'react'
import { useTranslation } from 'react-i18next'

import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'

import type { MfaSetup } from './mfa'

// The quiet border a QR code needs around it, in modules.
const QUIET = 4

/** Drawn as SVG by React, so the page needs no image from elsewhere and the
 * content security policy stays as it is. */
function QrCode({ value, label }: { value: string; label: string }) {
  const { modules } = create(value, { errorCorrectionLevel: 'M' })
  const side = modules.size + 2 * QUIET
  let path = ''
  modules.data.forEach((dark, index) => {
    if (!dark) return
    const x = (index % modules.size) + QUIET
    const y = Math.floor(index / modules.size) + QUIET
    path += `M${x} ${y}h1v1h-1z`
  })
  return (
    <svg
      role="img"
      aria-label={label}
      viewBox={`0 0 ${side} ${side}`}
      shapeRendering="crispEdges"
      // Black on white in both themes: many cameras do not read it inverted.
      className="size-48 rounded-md border bg-white"
    >
      <path d={path} fill="#000" />
    </svg>
  )
}

/** The QR code for an authenticator app, and the same secret as text. */
export function AuthenticatorSetup({ setup }: { setup: MfaSetup }) {
  const { t } = useTranslation()
  return (
    <div className="flex flex-col gap-3">
      <p className="text-sm text-muted-foreground">{t('mfa.scan')}</p>
      <QrCode value={setup.otpauth_uri} label={t('mfa.qrLabel')} />
      <div className="flex flex-col gap-1.5">
        <span className="text-sm font-medium">{t('mfa.secret')}</span>
        <code className="rounded-md border bg-background px-3 py-2 font-mono text-xs break-all select-all">
          {setup.secret.replace(/(.{4})(?=.)/g, '$1 ')}
        </code>
      </div>
    </div>
  )
}

export function MfaCodeField({
  value,
  onChange,
  withRecovery,
  autoFocus = false,
}: {
  value: string
  onChange: (value: string) => void
  // A recovery code is accepted too, once the second factor is on.
  withRecovery: boolean
  autoFocus?: boolean
}) {
  const { t } = useTranslation()
  const id = useId()
  const helpId = useId()
  return (
    <div className="flex flex-col gap-2">
      <Label htmlFor={id}>{t('mfa.code')}</Label>
      <Input
        id={id}
        // A recovery code has letters, so no numeric keyboard where it fits.
        inputMode={withRecovery ? 'text' : 'numeric'}
        autoComplete="one-time-code"
        autoCapitalize="none"
        spellCheck={false}
        maxLength={40}
        required
        value={value}
        onChange={(event) => onChange(event.target.value)}
        aria-describedby={helpId}
        autoFocus={autoFocus}
      />
      <p id={helpId} className="text-xs text-muted-foreground">
        {withRecovery ? t('mfa.codeOrRecoveryHelp') : t('mfa.codeHelp')}
      </p>
    </div>
  )
}

/** New recovery codes, shown this once. */
export function RecoveryCodes({ codes, onDone }: { codes: string[]; onDone: () => void }) {
  const { t } = useTranslation()
  const [copy, setCopy] = useState<'copied' | 'failed' | null>(null)

  const copyCodes = async () => {
    try {
      await navigator.clipboard.writeText(codes.join('\n'))
      setCopy('copied')
    } catch {
      setCopy('failed')
    }
  }

  return (
    <div className="flex flex-col gap-4">
      <p className="max-w-prose text-sm text-muted-foreground">{t('mfa.recoveryHelp')}</p>
      <ul
        aria-label={t('mfa.recoveryTitle')}
        className="grid w-fit gap-x-8 gap-y-1.5 rounded-md border bg-background px-4 py-3 font-mono text-xs select-all sm:grid-cols-2"
      >
        {codes.map((code) => (
          <li key={code}>{code}</li>
        ))}
      </ul>
      <div className="flex flex-wrap items-center gap-2">
        <Button variant="outline" onClick={() => void copyCodes()}>
          <Copy aria-hidden />
          {t('mfa.copyCodes')}
        </Button>
        <Button onClick={onDone}>{t('mfa.savedCodes')}</Button>
        <span role="status" className="text-sm text-muted-foreground">
          {copy === 'copied' ? t('mfa.copied') : copy === 'failed' ? t('mfa.copyFailed') : ''}
        </span>
      </div>
    </div>
  )
}
