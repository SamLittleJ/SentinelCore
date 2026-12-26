from datetime import timedelta

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.core.database import database_now
from app.core.metrics import record_security_event
from app.core.security import DUMMY_PASSWORD_HASH, hash_password, verify_password
from app.models.audit_log import AuditEventType, AuditLog
from app.models.security_event import (
    SecurityEvent,
    SecurityEventType,
    SecuritySeverity,
)
from app.models.user import User, UserRole
from app.schemas.user import UserCreate, UserFilters
from app.services.detection_service import run_detection
from app.services.organization_service import is_suspended
from app.services.pagination import fetch_page
from app.services.session_service import stage_revoke_all_sessions
from app.services.tenancy import Scope


def get_user_by_email(db: Session, email: str) -> User | None:
    statement = select(User).where(User.email == email)
    return db.scalar(statement)


def stage_user(
    db: Session, user_in: UserCreate, role: UserRole, organization_id: int | None
) -> User:
    """Add a new account to the session, unsaved; `commit_account_created`
    saves it. The unique indexes reject a taken email or username then, and
    the database rejects an owner with an organization or anyone else
    without one."""
    user = User(
        username=user_in.username,
        email=user_in.email,
        hashed_password=hash_password(user_in.password),
        role=role,
        organization_id=organization_id,
    )
    db.add(user)
    db.flush()  # Gives the account its id for the events.
    return user


def commit_account_created(
    db: Session,
    user: User,
    message: str,
    ip_address: str | None = None,
) -> User:
    """Commit a staged account together with its audit and security events,
    so either all three are stored or none are. The account is both the
    events' user and target, so detection sees the role it was created with."""
    security_event = SecurityEvent(
        event_type=SecurityEventType.USER_REGISTERED,
        severity=SecuritySeverity.INFO,
        user_id=user.id,
        target_user_id=user.id,
        organization_id=user.organization_id,
        email=user.email,
        ip_address=ip_address,
        source="backend",
        message=message,
    )
    db.add_all(
        [
            AuditLog(
                event_type=AuditEventType.USER_REGISTERED,
                user_id=user.id,
                target_user_id=user.id,
                organization_id=user.organization_id,
                email=user.email,
                ip_address=ip_address,
                message=message,
            ),
            security_event,
        ]
    )

    try:
        db.commit()
    except Exception:
        db.rollback()
        raise

    record_security_event(SecurityEventType.USER_REGISTERED, SecuritySeverity.INFO)
    run_detection(db, security_event)
    db.refresh(user)
    return user


class OwnerExistsError(Exception):
    pass


def create_owner(db: Session, user_in: UserCreate) -> User:
    """Create the organization's first owner, the account every other one is
    invited from. Refused once an owner exists, so this cannot become a
    second way in."""
    if db.scalar(select(User.id).where(User.role == UserRole.OWNER).limit(1)):
        raise OwnerExistsError("The organization already has an owner")
    user = stage_user(db, user_in, UserRole.OWNER, organization_id=None)
    return commit_account_created(
        db, user, f"Owner account created from the command line: {user.email}"
    )


def may_sign_in(db: Session, user: User) -> bool:
    """Whether `user` may use the application: active, in an organization
    that is not suspended. Members of a suspended organization get the same
    answer as deactivated accounts."""
    return user.is_active and not is_suspended(db, user.organization_id)


def authenticate_user(db: Session, email: str, password: str) -> User | None:
    user = get_user_by_email(db, email)
    if not user:
        verify_password(password, DUMMY_PASSWORD_HASH)
        return None

    if not verify_password(password, user.hashed_password):
        return None

    return user


def list_users(
    db: Session,
    filters: UserFilters,
    scope: Scope,
) -> tuple[list[User], int | None]:
    """One page of the users in `scope`, newest first, and the cursor for the
    next."""
    conditions = scope.conditions(User.organization_id)
    if filters.q is not None:
        # autoescape keeps % and _ in the search text literal.
        conditions.append(
            or_(
                User.email.contains(filters.q, autoescape=True),
                User.username.contains(filters.q, autoescape=True),
            )
        )
    if filters.role:
        conditions.append(User.role.in_(filters.role))
    if filters.is_active is not None:
        conditions.append(User.is_active.is_(filters.is_active))
    if filters.locked is True:
        conditions.append(User.locked_until > func.now())
    elif filters.locked is False:
        conditions.append(
            or_(User.locked_until.is_(None), User.locked_until <= func.now())
        )

    return fetch_page(db, User, filters, *conditions)


def get_user_by_id(db: Session, user_id: int) -> User | None:
    statement = select(User).where(User.id == user_id)
    return db.scalar(statement)


def role_name(actor: User) -> str:
    """The actor's role as written in event messages, e.g. "Security analyst"."""
    return actor.role.value.replace("_", " ").capitalize()


def commit_user_change(
    db: Session,
    user: User,
    actor: User,
    audit_event_type: AuditEventType,
    security_event_type: SecurityEventType,
    message: str,
    ip_address: str | None,
    severity: SecuritySeverity = SecuritySeverity.INFO,
) -> User:
    """Commit a staged change to `user` together with its audit and security
    events, so either all three are stored or none are. The events name
    `actor` as their user and `user` as their target."""
    security_event = SecurityEvent(
        event_type=security_event_type,
        severity=severity,
        user_id=actor.id,
        target_user_id=user.id,
        # The target's, even when the platform owner acts.
        organization_id=user.organization_id,
        email=actor.email,
        ip_address=ip_address,
        source="backend",
        message=message,
    )
    db.add_all(
        [
            AuditLog(
                event_type=audit_event_type,
                user_id=actor.id,
                target_user_id=user.id,
                organization_id=user.organization_id,
                email=actor.email,
                ip_address=ip_address,
                message=message,
            ),
            security_event,
        ]
    )

    try:
        db.commit()
    except Exception:
        db.rollback()
        raise

    record_security_event(security_event_type, severity)
    run_detection(db, security_event)
    db.refresh(user)
    return user


def update_user_role(
    db: Session,
    user: User,
    new_role: UserRole,
    actor: User,
    ip_address: str | None = None,
) -> User:
    previous_role = user.role

    if previous_role == new_role:
        return user  # No change needed

    message = (
        f"Owner changed role for user_id={user.id}"
        f" from {previous_role.value} to {new_role.value}"
    )

    user.role = new_role
    if previous_role == UserRole.USER:
        # The new role must have a second factor, which only a sign-in asks
        # for (services/mfa_service.py).
        revoked = stage_revoke_all_sessions(db, user.id)
        message += f"; signed out {revoked} session(s)"

    return commit_user_change(
        db=db,
        user=user,
        actor=actor,
        audit_event_type=AuditEventType.USER_ROLE_CHANGED,
        security_event_type=SecurityEventType.USER_ROLE_CHANGED,
        message=message,
        ip_address=ip_address,
    )


def update_user_status(
    db: Session,
    user: User,
    is_active: bool,
    actor: User,
    ip_address: str | None = None,
) -> User:
    if user.is_active == is_active:
        return user  # No change needed

    action = "activated" if is_active else "deactivated"
    message = f"{role_name(actor)} {action} user_id={user.id}"

    user.is_active = is_active
    if not is_active:
        # Committed together with the status change and its events.
        stage_revoke_all_sessions(db, user.id)

    return commit_user_change(
        db=db,
        user=user,
        actor=actor,
        audit_event_type=(
            AuditEventType.USER_ACTIVATED
            if is_active
            else AuditEventType.USER_DEACTIVATED
        ),
        security_event_type=(
            SecurityEventType.USER_ACTIVATED
            if is_active
            else SecurityEventType.USER_DEACTIVATED
        ),
        message=message,
        ip_address=ip_address,
    )


def revoke_all_user_sessions(
    db: Session,
    user: User,
    actor: User,
    reason: str,
    ip_address: str | None = None,
) -> int:
    """Revoke every active session of `user` on behalf of `actor`, together
    with the audit and security events. Returns the number revoked."""
    revoked = stage_revoke_all_sessions(db, user.id)
    message = (
        f"{role_name(actor)} revoked {revoked} session(s) "
        f"for user_id={user.id}. Reason: {reason}"
    )

    commit_user_change(
        db=db,
        user=user,
        actor=actor,
        audit_event_type=AuditEventType.ALL_SESSIONS_REVOKED,
        security_event_type=SecurityEventType.USER_SESSIONS_REVOKED,
        message=message,
        ip_address=ip_address,
    )
    return revoked


def is_account_locked(db: Session, user: User) -> bool:
    """Whether an operator's lock on `user` is in force now."""
    # Most accounts were never locked, which needs no clock query.
    return user.locked_until is not None and user.locked_until > database_now(db)


def lock_account(
    db: Session,
    user: User,
    actor: User,
    duration_hours: int,
    reason: str,
    ip_address: str | None = None,
) -> User:
    """Refuse logins to `user` for `duration_hours` and sign them out
    everywhere, on behalf of `actor`, who suspects a compromise.

    Locking an account that is already locked replaces the end time.
    """
    user.locked_until = database_now(db) + timedelta(hours=duration_hours)
    revoked = stage_revoke_all_sessions(db, user.id)
    message = (
        f"{role_name(actor)} locked user_id={user.id} for "
        f"{duration_hours} hour(s) and revoked {revoked} session(s). "
        f"Reason: {reason}"
    )

    return commit_user_change(
        db=db,
        user=user,
        actor=actor,
        audit_event_type=AuditEventType.ACCOUNT_LOCKED,
        security_event_type=SecurityEventType.ACCOUNT_LOCKED,
        message=message,
        ip_address=ip_address,
        severity=SecuritySeverity.INCIDENT,
    )


def unlock_account(
    db: Session,
    user: User,
    actor: User,
    ip_address: str | None = None,
) -> User:
    """Lift a lock on `user` before it expires."""
    if not is_account_locked(db, user):
        return user  # No change needed

    user.locked_until = None
    message = f"{role_name(actor)} unlocked user_id={user.id}"

    return commit_user_change(
        db=db,
        user=user,
        actor=actor,
        audit_event_type=AuditEventType.ACCOUNT_UNLOCKED,
        security_event_type=SecurityEventType.ACCOUNT_UNLOCKED,
        message=message,
        ip_address=ip_address,
    )
