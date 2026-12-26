"""The second factor: codes from an authenticator app (core/totp.py), and
recovery codes for when the phone is lost.

Accounts that reach other people's data must have one; for the rest it is
optional. A sign-in takes two steps: the right password opens a challenge,
and a right code turns the challenge into a session, so a stolen password
alone opens nothing. An account that must have a second factor and has none
yet sets it up in that same step.

A wrong code counts toward the email's lockout like a wrong password, or the
six digits could be guessed once the password is known.

Every check locks the account's row first, so two requests cannot both use
one code, one recovery code or one challenge.
"""

import base64
import secrets
from datetime import timedelta
from typing import NamedTuple

from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from app.core import totp
from app.core.config import settings
from app.core.database import database_now
from app.core.encryption import decrypt, encrypt
from app.core.secret_tokens import (
    hash_secret,
    issue_token,
    secret_matches,
    split_token,
)
from app.models.audit_log import AuditEventType
from app.models.mfa import MfaChallenge, MfaPurpose, MfaRecoveryCode
from app.models.security_event import SecurityEventType, SecuritySeverity
from app.models.user import User, UserRole
from app.services.audit_service import create_audit_log
from app.services.login_protection_service import lock_if_too_many_failures
from app.services.password_service import check_current_password
from app.services.security_event_service import create_security_event
from app.services.session_service import stage_revoke_all_sessions
from app.services.user_service import (
    commit_user_change,
    is_account_locked,
    may_sign_in,
    role_name,
)

CHALLENGE_SCHEME = "smc"
# The roles that read or change other people's accounts.
MFA_ROLES = frozenset({UserRole.OWNER, UserRole.ADMIN, UserRole.SECURITY_ANALYST})
RECOVERY_CODES = 10
# 80 random bits: too many to guess from the fast hash that is stored.
RECOVERY_CODE_BYTES = 10


class WrongCode(Exception):
    """The code was wrong or already used. `lockout_seconds` is set when this
    failure locked the email out."""

    def __init__(self, lockout_seconds: int = 0) -> None:
        super().__init__("Wrong code")
        self.lockout_seconds = lockout_seconds


class IssuedChallenge(NamedTuple):
    token: str
    # The authenticator secret to set up, when the account has none yet.
    secret: bytes | None


def must_have_mfa(user: User) -> bool:
    return user.role in MFA_ROLES


def _context(user: User) -> str:
    """Ties an encrypted secret to its account."""
    return f"mfa:user:{user.id}"


def _lock(db: Session, user_id: int) -> User | None:
    """The account's row as it is now, locked until the transaction ends."""
    return db.scalar(
        select(User)
        .where(User.id == user_id)
        # Not a full lock, so events that name the account can be written.
        .with_for_update(key_share=True)
        .execution_options(populate_existing=True)
    )


def open_challenge(db: Session, user: User, purpose: MfaPurpose) -> IssuedChallenge:
    """Ask `user`, whose password was just checked, for a code: from their
    authenticator app, or from the one they are about to set up."""
    secret = None if user.mfa_enabled else totp.new_secret()
    token = issue_token(CHALLENGE_SCHEME)
    db.add(
        MfaChallenge(
            prefix=token.prefix,
            secret_hash=token.secret_hash,
            purpose=purpose,
            user_id=user.id,
            organization_id=user.organization_id,
            pending_secret=encrypt(secret, _context(user)) if secret else None,
            expires_at=database_now(db)
            + timedelta(minutes=settings.mfa_challenge_minutes),
        )
    )
    db.commit()
    return IssuedChallenge(token.value, secret)


def find_challenge(
    db: Session, presented: str, purposes: frozenset[MfaPurpose]
) -> tuple[MfaChallenge, User] | None:
    """The challenge `presented` stands for and its account, both locked, if
    it can still be answered. Every failure looks the same to the caller."""
    parts = split_token(CHALLENGE_SCHEME, presented)
    if parts is None:
        return None
    prefix, secret = parts
    statement = select(MfaChallenge).where(MfaChallenge.prefix == prefix)
    challenge = db.scalar(statement)
    matches = secret_matches(secret, challenge.secret_hash if challenge else None)
    if challenge is None or not matches:
        return None

    user = _lock(db, challenge.user_id)
    # Read again under the lock: another request may have used it meanwhile.
    challenge = db.scalar(statement.execution_options(populate_existing=True))
    if user is None or challenge is None or challenge.purpose not in purposes:
        return None
    if (
        challenge.expires_at <= database_now(db)
        or challenge.failed_attempts >= settings.mfa_challenge_max_failures
        # The second factor was set up or reset since the challenge.
        or (challenge.pending_secret is None) != user.mfa_enabled
    ):
        return None
    if not may_sign_in(db, user) or is_account_locked(db, user):
        return None
    return challenge, user


def answer_challenge(
    db: Session,
    challenge: MfaChallenge,
    user: User,
    code: str,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> list[str] | None:
    """Check `code` against a challenge from `find_challenge`, in the same
    transaction, and use the challenge up. Returns the recovery codes when
    this set up the second factor, and raises WrongCode."""
    if challenge.pending_secret is None:
        if not _use_code(db, user, code, ip_address, user_agent):
            challenge.failed_attempts += 1
            raise _wrong_code(db, user, ip_address, user_agent)
        _drop_challenges(db, user)
        db.commit()
        return None

    step = totp.matching_step(
        decrypt(challenge.pending_secret, _context(user)),
        _normalized(code),
        database_now(db).timestamp(),
        last_step=None,
    )
    if step is None:
        challenge.failed_attempts += 1
        raise _wrong_code(db, user, ip_address, user_agent)
    user.mfa_secret = challenge.pending_secret
    user.mfa_last_step = step
    codes = _replace_recovery_codes(db, user)
    _drop_challenges(db, user)
    commit_user_change(
        db=db,
        user=user,
        actor=user,
        audit_event_type=AuditEventType.MFA_ENABLED,
        security_event_type=SecurityEventType.MFA_ENABLED,
        message="User turned on the second factor with an authenticator app",
        ip_address=ip_address,
    )
    return codes


def regenerate_recovery_codes(
    db: Session,
    user: User,
    password: str,
    code: str,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> list[str]:
    """Replace `user`'s recovery codes, used or not, with new ones."""
    _confirm(db, user, password, code, ip_address, user_agent)
    codes = _replace_recovery_codes(db, user)
    commit_user_change(
        db=db,
        user=user,
        actor=user,
        audit_event_type=AuditEventType.RECOVERY_CODES_REGENERATED,
        security_event_type=SecurityEventType.RECOVERY_CODES_REGENERATED,
        message="User replaced their recovery codes",
        ip_address=ip_address,
    )
    return codes


def disable_mfa(
    db: Session,
    user: User,
    password: str,
    code: str,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> None:
    """Turn `user`'s second factor off. The caller refuses an account that
    must have one."""
    _confirm(db, user, password, code, ip_address, user_agent)
    _clear(db, user)
    commit_user_change(
        db=db,
        user=user,
        actor=user,
        audit_event_type=AuditEventType.MFA_DISABLED,
        security_event_type=SecurityEventType.MFA_DISABLED,
        message="User turned off their second factor",
        ip_address=ip_address,
        severity=SecuritySeverity.WARN,
    )


def reset_mfa(
    db: Session,
    user: User,
    actor: User | None,
    reason: str,
    ip_address: str | None = None,
) -> int:
    """Remove `user`'s second factor, for a lost phone, and sign them out
    everywhere; returns how many sessions that ended. `actor` is None from
    the command line, where server access already means full trust."""
    _clear(db, user)
    revoked = stage_revoke_all_sessions(db, user.id)
    who = role_name(actor) if actor else "The command line"
    commit_user_change(
        db=db,
        user=user,
        actor=actor or user,
        audit_event_type=AuditEventType.MFA_RESET,
        security_event_type=SecurityEventType.MFA_RESET,
        message=(
            f"{who} reset the second factor of user_id={user.id} and revoked "
            f"{revoked} session(s). Reason: {reason}"
        ),
        ip_address=ip_address,
        severity=SecuritySeverity.WARN,
    )
    return revoked


def count_recovery_codes(db: Session, user: User) -> int:
    """How many of `user`'s recovery codes are still unused."""
    return db.execute(
        select(func.count(MfaRecoveryCode.id)).where(
            MfaRecoveryCode.user_id == user.id, MfaRecoveryCode.used_at.is_(None)
        )
    ).scalar_one()


def delete_expired_challenges(db: Session) -> int:
    deleted = db.scalars(
        delete(MfaChallenge)
        .where(MfaChallenge.expires_at <= func.now())
        .returning(MfaChallenge.id)
    ).all()
    db.commit()
    return len(deleted)


def _normalized(code: str) -> str:
    """`code` without the spaces and dashes people type or paste."""
    return "".join(code.split()).replace("-", "").lower()


def _use_code(
    db: Session,
    user: User,
    code: str,
    ip_address: str | None,
    user_agent: str | None,
) -> bool:
    """Whether `code` is right for `user`, whose row is locked: from the app,
    or a recovery code. A right code is used up."""
    if user.mfa_secret is None:
        return False
    code = _normalized(code)
    if len(code) == totp.DIGITS:
        step = totp.matching_step(
            decrypt(user.mfa_secret, _context(user)),
            code,
            database_now(db).timestamp(),
            user.mfa_last_step,
        )
        if step is None:
            return False
        user.mfa_last_step = step
        return True

    recovery = db.scalar(
        select(MfaRecoveryCode).where(
            MfaRecoveryCode.user_id == user.id,
            MfaRecoveryCode.code_hash == hash_secret(code),
            MfaRecoveryCode.used_at.is_(None),
        )
    )
    if recovery is None:
        return False
    recovery.used_at = database_now(db)
    db.flush()
    message = f"Recovery code used; {count_recovery_codes(db, user)} left"
    create_audit_log(
        db=db,
        event_type=AuditEventType.RECOVERY_CODE_USED,
        user=user,
        ip_address=ip_address,
        message=message,
    )
    create_security_event(
        db=db,
        event_type=SecurityEventType.RECOVERY_CODE_USED,
        severity=SecuritySeverity.WARN,
        user=user,
        ip_address=ip_address,
        user_agent=user_agent,
        message=message,
    )
    return True


def _wrong_code(
    db: Session, user: User, ip_address: str | None, user_agent: str | None
) -> WrongCode:
    """Record a wrong code, and lock the email out if it was the last failure
    allowed. The events' commit also stores what the caller staged."""
    message = f"Wrong second factor code for user: {user.email}"
    create_audit_log(
        db=db,
        event_type=AuditEventType.MFA_CODE_FAILED,
        user=user,
        ip_address=ip_address,
        message=message,
    )
    create_security_event(
        db=db,
        event_type=SecurityEventType.MFA_CODE_FAILED,
        severity=SecuritySeverity.WARN,
        user=user,
        ip_address=ip_address,
        user_agent=user_agent,
        message=message,
    )
    return WrongCode(lock_if_too_many_failures(db, user.email, user, ip_address))


def _confirm(
    db: Session,
    user: User,
    password: str,
    code: str,
    ip_address: str | None,
    user_agent: str | None,
) -> None:
    """Both factors again, before a change that would weaken them: an open
    session on an unattended computer is not enough."""
    check_current_password(
        db, user, password, "changing the second factor", ip_address, user_agent
    )
    _lock(db, user.id)
    if not _use_code(db, user, code, ip_address, user_agent):
        raise _wrong_code(db, user, ip_address, user_agent)


def _replace_recovery_codes(db: Session, user: User) -> list[str]:
    db.execute(delete(MfaRecoveryCode).where(MfaRecoveryCode.user_id == user.id))
    codes = [
        base64.b32encode(secrets.token_bytes(RECOVERY_CODE_BYTES)).decode().lower()
        for _ in range(RECOVERY_CODES)
    ]
    db.add_all(
        MfaRecoveryCode(
            user_id=user.id,
            organization_id=user.organization_id,
            code_hash=hash_secret(code),
        )
        for code in codes
    )
    return ["-".join(code[i : i + 4] for i in range(0, 16, 4)) for code in codes]


def _drop_challenges(db: Session, user: User) -> None:
    db.execute(delete(MfaChallenge).where(MfaChallenge.user_id == user.id))


def _clear(db: Session, user: User) -> None:
    user.mfa_secret = None
    user.mfa_last_step = None
    db.execute(delete(MfaRecoveryCode).where(MfaRecoveryCode.user_id == user.id))
    _drop_challenges(db, user)
