import { screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { http, HttpResponse } from 'msw'
import { describe, expect, it } from 'vitest'

import { renderApp } from '@/test/render'
import { server, signedInAs } from '@/test/server'

// Not a real token: the shape the API hands out.
const TOKEN = `scr_f0e1d2c3_${'example'.repeat(6)}`
const PASSWORD = 'o fraza noua si lunga'

const preview = {
  email: 'dana.ilie@example.com',
  expires_at: new Date(Date.now() + 20 * 3600_000).toISOString(),
}

function servePreview(answer: () => Response) {
  const requests: { url: string; body: unknown }[] = []
  server.use(
    http.post('/api/auth/password-resets/preview', async ({ request }) => {
      requests.push({ url: request.url, body: await request.json() })
      return answer()
    }),
  )
  return requests
}

const NOT_VALID = () =>
  HttpResponse.json(
    { detail: 'This password reset link is not valid. Ask for a new one.' },
    { status: 404 },
  )

function openReset(hash = `#${TOKEN}`) {
  signedInAs(null)
  return renderApp(`/reset-password${hash}`)
}

describe('reset password page', () => {
  it('says a link without a token is not valid, without asking the API', async () => {
    const requests = servePreview(() => HttpResponse.json(preview))
    openReset('')

    expect(await screen.findByRole('alert')).toHaveTextContent(
      'Acest link de resetare nu este valid. Cere unul nou.',
    )
    expect(requests).toHaveLength(0)
  })

  it('gives every invalid token the same answer', async () => {
    servePreview(NOT_VALID)
    openReset()

    expect(await screen.findByRole('alert')).toHaveTextContent(
      'Acest link de resetare nu este valid. Cere unul nou.',
    )
  })

  it('sends the token in the body and clears it from the address', async () => {
    const requests = servePreview(() => HttpResponse.json(preview))
    const { router } = openReset()

    expect(await screen.findByText('dana.ilie@example.com')).toBeInTheDocument()
    expect(requests).toEqual([
      { url: `${window.location.origin}/api/auth/password-resets/preview`, body: { token: TOKEN } },
    ])
    await waitFor(() => expect(router.state.location.hash).toBe(''))
    expect(router.state.location.pathname).toBe('/reset-password')
  })

  it('saves the new password and opens sign-in with the email filled in', async () => {
    const user = userEvent.setup()
    servePreview(() => HttpResponse.json(preview))
    const accepted: unknown[] = []
    server.use(
      http.post('/api/auth/password-resets/accept', async ({ request }) => {
        accepted.push(await request.json())
        return new HttpResponse(null, { status: 204 })
      }),
    )
    openReset()

    const submit = await screen.findByRole('button', { name: 'Salvează parola' })
    await user.type(screen.getByLabelText('Parolă nouă'), 'scurta')
    await user.type(screen.getByLabelText('Repetă parola'), 'scurta')
    expect(submit).toBeDisabled()
    await user.clear(screen.getByLabelText('Parolă nouă'))
    await user.clear(screen.getByLabelText('Repetă parola'))
    await user.type(screen.getByLabelText('Parolă nouă'), PASSWORD)
    await user.type(screen.getByLabelText('Repetă parola'), PASSWORD)
    await user.click(submit)

    expect(await screen.findByRole('heading', { name: 'Autentificare' })).toBeInTheDocument()
    expect(accepted).toEqual([{ token: TOKEN, password: PASSWORD }])
    expect(screen.getByRole('status')).toHaveTextContent('Parola a fost schimbată.')
    expect(screen.getByLabelText('Email')).toHaveValue('dana.ilie@example.com')
  })

  it('says so when the link was used meanwhile', async () => {
    const user = userEvent.setup()
    servePreview(() => HttpResponse.json(preview))
    server.use(http.post('/api/auth/password-resets/accept', NOT_VALID))
    openReset()

    await user.type(await screen.findByLabelText('Parolă nouă'), PASSWORD)
    await user.type(screen.getByLabelText('Repetă parola'), PASSWORD)
    await user.click(screen.getByRole('button', { name: 'Salvează parola' }))

    expect(await screen.findByRole('alert')).toHaveTextContent(
      'Acest link de resetare nu este valid.',
    )
  })
})
