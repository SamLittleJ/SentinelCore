# Second factor codes guessed (MFA_CODE_FAILURES_DETECTED)

**Severity:** incident. **MITRE ATT&CK:** T1110.001 (Password Guessing). **Comes from:** the detection rule `detect_mfa_code_failures`: three wrong codes for one account within 15 minutes (`DETECTION_MFA_MIN_FAILURES`, `DETECTION_MFA_WINDOW_MINUTES`).

## What it means
Someone typed wrong second factor codes for the account. A code is asked for only after the right password, or, on the account page, from an open session. So either the person has trouble with their phone, or **someone else already knows the password**.

## Impact
Nobody got in: a wrong code opens no session, and at the fifth failure in the lockout's window the email is locked. But the password must be treated as known until the person says the attempts were theirs.

## First checks
1. In the console, Organization → Security events, open the alert, then the account. Note the address of the `Wrong sign-in code` events.
2. The same from the database:
   ```bash
   sql "SELECT created_at, event_type, ip_address FROM security_events WHERE user_id = <id> ORDER BY id DESC LIMIT 20"
   ```
3. Compare that address with the account's earlier successful sign-ins. A known address right before a successful sign-in is usually a mistyped code or a phone whose clock is off.
4. Ask the person, on a channel other than their account's email.

## Stop the damage
If the attempts were not theirs:
1. Close their sessions and lock the account for 24 hours, from the account page.
2. Make a password reset link and hand it to them on a trusted channel. The second factor held, so it does not need a reset.
3. Look for the same address in other accounts' events: a list of stolen passwords is seldom tried on one account only.

## It is over when
- the password was changed, or the person confirmed the attempts;
- no new wrong codes for the account for a day.

## Escalate
A `LOGIN_SUCCESS` from the same address after the wrong codes, or a `RECOVERY_CODE_USED` the person does not recognize, means the attacker got in: treat everything the account did since as theirs (audit log, filtered by the account).

## Links
[`docs/04-threat-model.md`](../04-threat-model.md) (T-97, T-98), [ADR 0013](../adr/0013-second-factor.md), `backend/app/services/mfa_service.py`.
