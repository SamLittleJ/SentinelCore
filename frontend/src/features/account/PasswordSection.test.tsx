import { screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { http, HttpResponse } from 'msw'
import { describe, expect, it } from 'vitest'

import { renderApp } from '@/test/render'
import { makeUser, server, signedInAs } from '@/test/server'

const CURRENT = 'parola-de-acum-1'
const NEXT = 'o parola noua si lunga'

function serveChange(answer: () => Response) {
  const bodies: unknown[] = []
  server.use(
    http.post('/api/users/me/password', async ({ request }) => {
      bodies.push(await request.json())
      return answer()
    }),
  )
  return bodies
}

async function openSection() {
  signedInAs(makeUser())
  renderApp('/me')
  return screen.findByRole('region', { name: 'Parolă' })
}

async function fill(section: HTMLElement, current: string, next: string, repeat = next) {
  const user = userEvent.setup()
  await user.type(within(section).getByLabelText('Parola curentă'), current)
  await user.type(within(section).getByLabelText('Parola nouă'), next)
  await user.type(within(section).getByLabelText('Repetă parola nouă'), repeat)
  return user
}

describe('password section', () => {
  it('changes the password and says how many other sessions were closed', async () => {
    const bodies = serveChange(() => HttpResponse.json({ revoked_sessions: 2 }))
    const section = await openSection()

    const user = await fill(section, CURRENT, NEXT)
    await user.click(within(section).getByRole('button', { name: 'Schimbă parola' }))

    expect(await within(section).findByRole('status')).toHaveTextContent(
      'Parola a fost schimbată. Am închis 2 alte sesiuni.',
    )
    expect(bodies).toEqual([{ current_password: CURRENT, new_password: NEXT }])
    // The fields are emptied, so the passwords do not stay on screen.
    expect(within(section).getByLabelText('Parola curentă')).toHaveValue('')
  })

  it('says so when there was no other session to close', async () => {
    serveChange(() => HttpResponse.json({ revoked_sessions: 0 }))
    const section = await openSection()

    const user = await fill(section, CURRENT, NEXT)
    await user.click(within(section).getByRole('button', { name: 'Schimbă parola' }))

    expect(await within(section).findByRole('status')).toHaveTextContent(
      'Parola a fost schimbată. Nu aveai alte sesiuni deschise.',
    )
  })

  it('keeps the button off until the new password is valid, repeated and new', async () => {
    serveChange(() => HttpResponse.json({ revoked_sessions: 0 }))
    const section = await openSection()
    const submit = within(section).getByRole('button', { name: 'Schimbă parola' })

    const user = await fill(section, CURRENT, CURRENT)
    expect(submit).toBeDisabled()
    await user.clear(within(section).getByLabelText('Parola nouă'))
    await user.type(within(section).getByLabelText('Parola nouă'), 'scurta')
    expect(submit).toBeDisabled()
    await user.clear(within(section).getByLabelText('Parola nouă'))
    await user.type(within(section).getByLabelText('Parola nouă'), NEXT)
    await user.clear(within(section).getByLabelText('Repetă parola nouă'))
    await user.type(within(section).getByLabelText('Repetă parola nouă'), `${NEXT}!`)
    expect(within(section).getByText('Parolele nu coincid.')).toBeInTheDocument()
    expect(submit).toBeDisabled()
  })

  it('says when the current password is wrong', async () => {
    serveChange(() =>
      HttpResponse.json({ detail: 'The current password is not correct' }, { status: 400 }),
    )
    const section = await openSection()

    const user = await fill(section, 'nu-e-parola-buna', NEXT)
    await user.click(within(section).getByRole('button', { name: 'Schimbă parola' }))

    expect(await within(section).findByRole('alert')).toHaveTextContent(
      'Parola curentă nu este corectă.',
    )
  })

  it('says how long to wait after too many wrong passwords', async () => {
    serveChange(
      () =>
        new HttpResponse(JSON.stringify({ detail: 'Too many failed login attempts' }), {
          status: 429,
          headers: { 'Content-Type': 'application/json', 'Retry-After': '840' },
        }),
    )
    const section = await openSection()

    const user = await fill(section, 'nu-e-parola-buna', NEXT)
    await user.click(within(section).getByRole('button', { name: 'Schimbă parola' }))

    expect(await within(section).findByRole('alert')).toHaveTextContent(
      'Încearcă din nou peste 14 minute.',
    )
    expect(screen.getByRole('heading', { name: 'Profilul meu' })).toBeInTheDocument()
  })
})
