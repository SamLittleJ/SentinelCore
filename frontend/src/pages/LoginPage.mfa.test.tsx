import { screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { http, HttpResponse } from 'msw'
import { describe, expect, it } from 'vitest'

import { renderApp } from '@/test/render'
import { makeUser, server, signedInAs } from '@/test/server'

const SETUP = {
  secret: 'JBSWY3DPEHPK3PXPJBSWY3DPEHPK3PXP',
  otpauth_uri:
    'otpauth://totp/SentinelCore:ana%40example.com?secret=JBSWY3DPEHPK3PXPJBSWY3DPEHPK3PXP&issuer=SentinelCore',
}
const CODES = ['aaaa-bbbb-cccc-dddd', 'eeee-ffff-gggg-hhhh']

/** The password is right; the second step is answered by `answer`. */
function serveSecondStep(setup: typeof SETUP | null, answer: (() => Response)[]) {
  const bodies: unknown[] = []
  signedInAs(null)
  server.use(
    http.post('/api/auth/session', () =>
      HttpResponse.json({
        status: setup ? 'mfa_enrollment_required' : 'mfa_required',
        challenge_token: 'smc_abc',
        expires_in: 300,
        setup,
      }),
    ),
    http.post('/api/auth/mfa', async ({ request }) => {
      bodies.push(await request.json())
      return answer.shift()!()
    }),
  )
  return bodies
}

function signedIn(recovery_codes: string[] | null = null) {
  return () => {
    signedInAs(makeUser('admin'))
    return HttpResponse.json({ token: null, recovery_codes })
  }
}

const refused = (status: number) => () => HttpResponse.json({ detail: 'no' }, { status })

async function passPassword(path = '/login') {
  const app = renderApp(path)
  const user = userEvent.setup()
  await user.type(await screen.findByLabelText('Email'), 'ana@example.com')
  await user.type(screen.getByLabelText('Parolă'), 'testpassword')
  await user.click(screen.getByRole('button', { name: 'Autentifică-te' }))
  await screen.findByLabelText('Cod')
  return { ...app, user }
}

describe('the second step of a sign-in', () => {
  it('opens the account only after the code', async () => {
    const bodies = serveSecondStep(null, [signedIn()])
    const { router, user } = await passPassword('/login?next=%2Fme%2Fsessions')

    expect(router.state.location.pathname).toBe('/login')
    expect(screen.queryByRole('img')).not.toBeInTheDocument()
    await user.type(screen.getByLabelText('Cod'), '123456')
    await user.click(screen.getByRole('button', { name: 'Autentifică-te' }))

    expect(await screen.findByRole('heading', { name: 'Sesiunile mele' })).toBeInTheDocument()
    expect(bodies).toEqual([{ challenge_token: 'smc_abc', code: '123456' }])
  })

  it('says a code is wrong, empties the field and lets another be tried', async () => {
    serveSecondStep(null, [refused(401), signedIn()])
    const { user } = await passPassword()

    await user.type(screen.getByLabelText('Cod'), '000000')
    await user.click(screen.getByRole('button', { name: 'Autentifică-te' }))
    expect(await screen.findByRole('alert')).toHaveTextContent('Codul este greșit')
    expect(screen.getByLabelText('Cod')).toHaveValue('')

    await user.type(screen.getByLabelText('Cod'), '123456')
    await user.click(screen.getByRole('button', { name: 'Autentifică-te' }))
    expect(await screen.findByRole('heading', { name: 'Profilul meu' })).toBeInTheDocument()
  })

  it('goes back to the password when the step has expired', async () => {
    serveSecondStep(null, [refused(404)])
    const { user } = await passPassword()

    await user.type(screen.getByLabelText('Cod'), '123456')
    await user.click(screen.getByRole('button', { name: 'Autentifică-te' }))

    expect(await screen.findByRole('alert')).toHaveTextContent('Acest pas a expirat')
    expect(screen.getByLabelText('Parolă')).toHaveValue('')
  })

  it('sets the app up for a role that needs it, and keeps the recovery codes on screen', async () => {
    serveSecondStep(SETUP, [signedIn(CODES)])
    const { router, user } = await passPassword()

    expect(
      screen.getByRole('img', { name: 'Cod QR pentru aplicația de autentificare' }),
    ).toBeInTheDocument()
    expect(screen.getByText('JBSW Y3DP EHPK 3PXP JBSW Y3DP EHPK 3PXP')).toBeInTheDocument()
    await user.type(screen.getByLabelText('Cod'), '123456')
    await user.click(screen.getByRole('button', { name: 'Autentifică-te' }))

    const list = await screen.findByRole('list', { name: 'Coduri de recuperare' })
    expect(within(list).getAllByRole('listitem').map((item) => item.textContent)).toEqual(CODES)
    // The session is open, yet the page waits until the codes are saved.
    expect(router.state.location.pathname).toBe('/login')
    await user.click(screen.getByRole('button', { name: 'Am salvat codurile' }))
    await waitFor(() => expect(router.state.location.pathname).toBe('/me'))
  })
})
