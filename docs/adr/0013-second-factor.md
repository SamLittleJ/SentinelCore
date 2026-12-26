# 0013. A second factor with TOTP, mandatory for the roles that reach other people's data

- **Status:** Accepted
- **Date:** 2026-12-25

## Context and problem

One stolen password opened an account, an admin's or the owner's included. SentinelCore detects password guessing and unfamiliar sign-ins, but only raises alerts (0003), so a password that was already known let an attacker in.

## Considered options

- WebAuthn (passkeys, security keys): resists phishing, but needs a stable domain and much more interface; left as future work.
- Codes by SMS or email: the application sends neither, and both channels can be taken over.
- A policy per organization on who needs it: one more setting to get wrong.
- TOTP from an authenticator app (RFC 6238), mandatory for the owner, admins and analysts, optional for users (chosen).

## Decision

A sign-in has two steps. The right password opens a challenge (one use, five minutes, five wrong codes, stored as a hash); a right code turns it into a session. A privileged account without a second factor gets no session: it sets the factor up in that same step. Codes are accepted one step early or late and never twice. Wrong codes count toward the email's lockout and the address's limit.

Ten recovery codes, stored as hashes, cover a lost phone; after them, an operator with the right rank resets the factor, or the command line for the owner. The secrets are encrypted with AES-256-GCM under `MFA_ENCRYPTION_KEY`, bound to their account. The codes are computed with the standard library and checked against the RFC's vectors; `cryptography` is the only new dependency of the API.

## Consequences

- Good: A stolen password alone opens no privileged account, and guessing codes raises an incident.
- Good: A copy of the database holds no usable secret without the key.
- Bad: TOTP does not resist phishing: a fake page can relay a code within its half minute.
- Bad: Whoever signs in first to a privileged account without a second factor sets it up, so a password stolen before that is enough.
- Bad: The key cannot be rotated yet; losing it means every account sets its app up again.

## More information

Decisions log: [Second factor (TOTP)](../02-decisions-log.md#second-factor-totp). Threats: T-97 to T-101 in the [threat model](../04-threat-model.md).
