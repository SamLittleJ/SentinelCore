"""Changing a password, and the reset link for a forgotten one.

A signed-in person changes their own password by giving the current one; a
wrong current password counts as a failed sign-in, so this cannot become a
way to guess it without the lockout. The change signs out every other
session, so whoever got in with the old password is shut out.

There is no email to send a reset link by, so an admin or the owner makes
one and hands it over themselves, as with invitations. The person opens it
and picks the new password, so the operator never knows it. A token reads
`scr_<prefix>_<secret>` (core/secret_tokens.py) and works once, until it
expires. Who may make a link is checked again when it is used: a link is
worth only what its author may still do.
"""

import uuid
from datetime import timedelta

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import database_now
from app.core.secret_tokens import issue_token, secret_matches, split_token
from app.core.security import hash_password, verify_password
from app.models.audit_log import AuditEventType
from app.models.password_reset import PasswordReset
from app.models.security_event import SecurityEventType, SecuritySeverity
from app.models.user import User, UserRole
from app.services.audit_service import create_audit_log
from app.services.login_protection_service import lock_if_too_many_failures
from app.services.organization_service import is_suspended
from app.services.security_event_service import create_security_event
from app.services.session_service import stage_revoke_all_sessions
from app.services.user_service import commit_user_change, role_name

PASSWORD_RESET_SCHEME = "scr"  # nosec B105
# Who makes reset links: the roles that manage accounts.
RESET_ROLES = frozenset({UserRole.ADMIN, UserRole.OWNER})


class WrongCurrentPassword(Exception):
    """The current password given was wrong. `lockout_seconds` is set when
    this failure locked the email out."""

    def __init__(self, lockout_seconds: int = 0) -> None:
        super().__init__("Wrong current password")
        self.lockout_seconds = lockout_seconds


def check_current_password(
    db: Session,
    user: User,
    password: str,
    action: str,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> None:
    """Raise WrongCurrentPassword unless `password` is `user`'s, asked again
    for `action`. A wrong one is recorded as a failed sign-in for the email,
    and locks it out if it was the last failure allowed."""
    if verify_password(password, user.hashed_password):
        return
    message = f"Wrong current password while {action}: {user.email}"
    create_audit_log(
        db=db,
        event_type=AuditEventType.LOGIN_FAILED,
        user=user,
        ip_address=ip_address,
        message=message,
    )
    create_security_event(
        db=db,
        event_type=SecurityEventType.LOGIN_FAILED,
        severity=SecuritySeverity.WARN,
        user=user,
        email=user.email,
        ip_address=ip_address,
        user_agent=user_agent,
        message=message,
    )
    raise WrongCurrentPassword(
        lock_if_too_many_failures(db, user.email, user, ip_address)
    )


def change_password(
    db: Session,
    user: User,
    current_password: str,
    new_password: str,
    keep_session_id: uuid.UUID,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> int:
    """Set `user`'s password to `new_password` if `current_password` is right,
    sign out every session but `keep_session_id`, and return how many were
    signed out. The caller refuses a locked-out email first; a wrong current
    password raises WrongCurrentPassword."""
    check_current_password(
        db, user, current_password, "changing the password", ip_address, user_agent
    )

    user.hashed_password = hash_password(new_password)
    revoked = stage_revoke_all_sessions(db, user.id, keep_session_id=keep_session_id)
    commit_user_change(
        db=db,
        user=user,
        actor=user,
        audit_event_type=AuditEventType.PASSWORD_CHANGED,
        security_event_type=SecurityEventType.PASSWORD_CHANGED,
        message=(
            f"User changed their password and signed out {revoked} other session(s)"
        ),
        ip_address=ip_address,
    )
    return revoked


def may_reset_password(actor: User, target: User) -> bool:
    """The account management hierarchy (api/routes/admin_users.py): an
    active admin or owner, not on their own account nor on an owner's, and
    only an owner on an admin's."""
    return (
        actor.is_active
        and actor.role in RESET_ROLES
        and actor.id != target.id
        and target.role != UserRole.OWNER
        and not (actor.role == UserRole.ADMIN and target.role == UserRole.ADMIN)
    )


def create_password_reset(
    db: Session,
    target: User,
    actor: User,
    reason: str,
    ip_address: str | None = None,
) -> tuple[PasswordReset, str]:
    """Make a reset link for `target`, revoking any open one, and return it
    with its full token, which is never available again. The caller checks
    `may_reset_password`; `target` belongs to an organization, since only
    the owner has none."""
    if target.organization_id is None:
        raise ValueError("The owner resets their password from the command line")
    now = database_now(db)
    replaced = db.scalars(
        update(PasswordReset)
        .where(
            PasswordReset.user_id == target.id,
            PasswordReset.used_at.is_(None),
            PasswordReset.revoked_at.is_(None),
        )
        .values(revoked_at=now)
        .returning(PasswordReset.id)
    ).all()
    token = issue_token(PASSWORD_RESET_SCHEME)
    reset = PasswordReset(
        prefix=token.prefix,
        secret_hash=token.secret_hash,
        user_id=target.id,
        organization_id=target.organization_id,
        created_by_id=actor.id,
        expires_at=now + timedelta(hours=settings.password_reset_expire_hours),
    )
    db.add(reset)
    db.flush()
    message = (
        f"{role_name(actor)} created password reset link {token.prefix} for "
        f"user_id={target.id}, valid for {settings.password_reset_expire_hours} "
        f"hours. Reason: {reason}"
    )
    if replaced:
        message += f"; replaced {len(replaced)} earlier link(s)"
    commit_user_change(
        db=db,
        user=target,
        actor=actor,
        audit_event_type=AuditEventType.PASSWORD_RESET_CREATED,
        security_event_type=SecurityEventType.PASSWORD_RESET_CREATED,
        message=message,
        ip_address=ip_address,
        severity=SecuritySeverity.WARN,
    )
    db.refresh(reset)
    return reset, token.value


def find_open_password_reset(
    db: Session, presented: str, *, for_update: bool = False
) -> tuple[PasswordReset, User] | None:
    """The link `presented` stands for and its account, if it can still be
    used: known, matching, neither used, revoked nor expired, for an account
    that may sign in, and its author may still reset that account's
    password. Every failure looks the same to the caller.

    `for_update` locks the row until the transaction ends, so two requests
    with the same token cannot both use it."""
    parts = split_token(PASSWORD_RESET_SCHEME, presented)
    if parts is None:
        return None
    prefix, secret = parts

    statement = select(PasswordReset).where(PasswordReset.prefix == prefix)
    if for_update:
        statement = statement.with_for_update()
    reset = db.scalar(statement)
    matches = secret_matches(secret, reset.secret_hash if reset else None)
    if reset is None or not matches:
        return None
    if (
        reset.used_at is not None
        or reset.revoked_at is not None
        or reset.expires_at <= database_now(db)
    ):
        return None
    target = db.get(User, reset.user_id)
    author = db.get(User, reset.created_by_id)
    if target is None or author is None or not may_reset_password(author, target):
        return None
    if not target.is_active or is_suspended(db, target.organization_id):
        return None
    return reset, target


def use_password_reset(
    db: Session,
    reset: PasswordReset,
    target: User,
    new_password: str,
    ip_address: str | None = None,
) -> None:
    """Set the password `reset` was made for, use the link up and sign the
    account out everywhere. The second factor stays as it was: a reset
    password does not skip it.

    `reset` comes from `find_open_password_reset(..., for_update=True)` in
    the same transaction."""
    reset.used_at = database_now(db)
    target.hashed_password = hash_password(new_password)
    revoked = stage_revoke_all_sessions(db, target.id)
    commit_user_change(
        db=db,
        user=target,
        actor=target,
        audit_event_type=AuditEventType.PASSWORD_RESET,
        security_event_type=SecurityEventType.PASSWORD_RESET,
        message=(
            f"Password reset with link {reset.prefix} made by "
            f"user_id={reset.created_by_id}; signed out {revoked} session(s)"
        ),
        ip_address=ip_address,
    )


def reset_password_from_cli(db: Session, user: User, new_password: str) -> int:
    """Set `user`'s password from the command line, where server access
    already means full trust, and sign them out everywhere. For the owner,
    who has nobody above them to make a link."""
    user.hashed_password = hash_password(new_password)
    revoked = stage_revoke_all_sessions(db, user.id)
    commit_user_change(
        db=db,
        user=user,
        actor=user,
        audit_event_type=AuditEventType.PASSWORD_RESET,
        security_event_type=SecurityEventType.PASSWORD_RESET,
        message=(
            f"Password reset from the command line; signed out {revoked} session(s)"
        ),
        ip_address=None,
    )
    return revoked
