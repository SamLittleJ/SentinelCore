# Second factor reset (MFA_RESET_DETECTED)

**Severity:** warning. **MITRE ATT&CK:** T1556.006 (Modify Authentication Process: Multi-Factor Authentication). **Comes from:** the detection rule `detect_mfa_reset`: an operator, or the server's command line, removed an account's second factor.

## What it means
The account can now be entered with the password alone, or, for a privileged role, whoever signs in next with the password sets up **their own** phone. It is the normal help for a lost phone, and also what someone with an operator's session would do to take over another account.

## Impact
Until the person signs in and sets the second factor up again, the password is the only protection.

## First checks
1. In the console, Organization → Audit log: the `Two-step sign-in reset` record names the operator, the account and the reason. From the command line, the record names the account itself.
2. Ask the operator, in person or by phone, whether they did it and how they checked who was asking.
3. Ask the account's owner whether they asked for it.
4. What followed on the account: `Two-step sign-in turned on`, then the sign-in, and from which address.
   ```bash
   sql "SELECT created_at, event_type, ip_address FROM security_events WHERE user_id = <id> OR target_user_id = <id> ORDER BY id DESC LIMIT 20"
   ```

## Stop the damage
If either of them says no:
1. Lock the account and close its sessions.
2. Do the same for the operator's account: its session or password is in someone else's hands. Reset its password and its second factor.
3. Check what the operator's account did since its last sign-in that was certainly theirs: roles granted, invitations, reset links, API keys.
4. For the owner's account, use the server: `python -m app.cli reset-password` and `reset-mfa`.

## It is over when
- both people confirmed the reset, and the account has its second factor again (`Two-step sign-in: On` on the account page).

## Escalate
A reset nobody admits to is a compromised operator account: treat it as an incident of the whole organization.

## Links
[`docs/04-threat-model.md`](../04-threat-model.md) (T-99), [ADR 0013](../adr/0013-second-factor.md), `backend/app/services/mfa_service.py`.
