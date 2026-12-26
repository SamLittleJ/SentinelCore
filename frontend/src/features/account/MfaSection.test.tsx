import { screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { http, HttpResponse } from 'msw'
import { describe, expect, it } from 'vitest'

import { renderApp } from '@/test/render'
import { makeUser, server, signedInAs } from '@/test/server'

const CODES = ['aaaa-bbbb-cccc-dddd', 'eeee-ffff-gggg-hhhh']

function serveStatus(status: { enabled: boolean; required?: boolean; left?: number }) {
  server.use(
    http.get('/api/users/me/mfa', () =>
      HttpResponse.json({
        enabled: status.enabled,
        required: status.required ?? false,
        recovery_codes_left: status.left ?? 0,
      }),
    ),
  )
}

async function openSection() {
  signedInAs(makeUser())
  renderApp('/me')
  const section = await screen.findByRole('region', { name: 'Autentificare în doi pași' })
  return { section, user: userEvent.setup() }
}

describe('two-step sign-in section', () => {
  it('turns it on: password, QR code, first code, recovery codes', async () => {
    serveStatus({ enabled: false })
    const bodies: unknown[] = []
    server.use(
      http.post('/api/users/me/mfa/enroll', async ({ request }) => {
        bodies.push(await request.json())
        return HttpResponse.json({
          status: 'mfa_enrollment_required',
          challenge_token: 'smc_abc',
          expires_in: 300,
          setup: { secret: 'JBSWY3DP', otpauth_uri: 'otpauth://totp/a?secret=JBSWY3DP' },
        })
      }),
      http.post('/api/users/me/mfa/confirm', async ({ request }) => {
        bodies.push(await request.json())
        return HttpResponse.json({ recovery_codes: CODES })
      }),
    )
    const { section, user } = await openSection()

    await user.click(await within(section).findByRole('button', { name: 'Activează' }))
    await user.type(within(section).getByLabelText('Parola curentă'), 'parola-mea-lunga')
    await user.click(within(section).getByRole('button', { name: 'Continuă' }))
    expect(await within(section).findByRole('img')).toBeInTheDocument()
    await user.type(within(section).getByLabelText('Cod'), '123456')
    serveStatus({ enabled: true, left: 10 })
    await user.click(within(section).getByRole('button', { name: 'Activează' }))

    const list = await screen.findByRole('list', { name: 'Coduri de recuperare' })
    expect(within(list).getByText(CODES[0])).toBeInTheDocument()
    await user.click(screen.getByRole('button', { name: 'Am salvat codurile' }))
    expect(await screen.findByText(/Mai ai 10 coduri de recuperare/)).toBeInTheDocument()
    expect(screen.queryByText(CODES[0])).not.toBeInTheDocument()
    expect(bodies).toEqual([
      { current_password: 'parola-mea-lunga' },
      { challenge_token: 'smc_abc', code: '123456' },
    ])
  })

  it('turns it off only with the password and a code', async () => {
    serveStatus({ enabled: true, left: 10 })
    const bodies: unknown[] = []
    let answer = () => HttpResponse.json({ detail: 'no' }, { status: 400 }) as Response
    server.use(
      http.post('/api/users/me/mfa/disable', async ({ request }) => {
        bodies.push(await request.json())
        return answer()
      }),
    )
    const { section, user } = await openSection()

    await user.click(await within(section).findByRole('button', { name: 'Dezactivează' }))
    const submit = within(section).getByRole('button', { name: 'Dezactivează' })
    await user.type(within(section).getByLabelText('Parola curentă'), 'parola-mea-lunga')
    expect(submit).toBeDisabled()
    await user.type(within(section).getByLabelText('Cod'), '000000')
    await user.click(submit)
    expect(await within(section).findByRole('alert')).toHaveTextContent(
      'Parola sau codul nu este corect.',
    )

    answer = () => new HttpResponse(null, { status: 204 })
    serveStatus({ enabled: false })
    await user.type(within(section).getByLabelText('Cod'), '123456')
    await user.click(submit)
    expect(await within(section).findByText('Nu este activă.')).toBeInTheDocument()
    expect(bodies.at(-1)).toEqual({ current_password: 'parola-mea-lunga', code: '123456' })
  })

  it('does not offer turning it off to a role that needs it', async () => {
    serveStatus({ enabled: true, required: true, left: 10 })
    const { section } = await openSection()

    expect(
      await within(section).findByRole('button', { name: 'Coduri de recuperare noi' }),
    ).toBeInTheDocument()
    expect(within(section).queryByRole('button', { name: 'Dezactivează' })).not.toBeInTheDocument()
    expect(within(section).queryByText(/Generează coduri noi/)).not.toBeInTheDocument()
  })

  it.each([
    [2, 'Mai ai 2 coduri de recuperare.'],
    [0, 'Nu mai ai coduri de recuperare.'],
  ])('suggests new recovery codes with %i left', async (left, text) => {
    serveStatus({ enabled: true, left })
    const { section } = await openSection()

    expect(await within(section).findByText(new RegExp(text))).toBeInTheDocument()
    expect(within(section).getByText(/Generează coduri noi/)).toBeInTheDocument()
  })
})
