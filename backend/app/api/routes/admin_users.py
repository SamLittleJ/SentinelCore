from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.api.deps import get_client_ip, get_db, read_scope, require_role
from app.models.audit_log import AuditEventType
from app.models.user import User, UserRole
from app.schemas.mfa import MfaResetRequest
from app.schemas.pagination import Page
from app.schemas.password import PasswordResetCreate, PasswordResetCreated
from app.schemas.security_event import AccountActivityFilters, SecurityEventRead
from app.schemas.user import (
    AccountLockRequest,
    SessionsRevoked,
    SessionsRevokeRequest,
    UserFilters,
    UserRead,
    UserRoleUpdate,
    UserStatusUpdate,
)
from app.services.audit_service import audit_read, create_audit_log
from app.services.mfa_service import reset_mfa
from app.services.password_service import create_password_reset
from app.services.security_event_service import list_user_activity
from app.services.tenancy import scope_of
from app.services.user_service import (
    get_user_by_id,
    list_users,
    lock_account,
    revoke_all_user_sessions,
    unlock_account,
    update_user_role,
    update_user_status,
)

router = APIRouter(prefix="/admin/users", tags=["admin-users"])


# Analysts read accounts to investigate and contain suspected compromises;
# changing roles and status stays with admins.
# Reads are recorded only in the audit log: viewing accounts is an audit fact,
# not a security signal, as for the event and log listings.
READ_ROLES = (UserRole.ADMIN, UserRole.OWNER, UserRole.SECURITY_ANALYST)
CONTAINMENT_ROLES = READ_ROLES


def _get_user_or_404(db: Session, user_id: int, actor: User) -> User:
    """The account `user_id`, if `actor` may see it. An account of another
    organization, or the platform owner's for a member, answers exactly as a
    missing one, so ids cannot be probed across organizations."""
    user = get_user_by_id(db, user_id)
    if user is None or not scope_of(actor).includes(user.organization_id):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        )
    return user


@router.get("", response_model=Page[UserRead])
def read_users(
    db: Annotated[Session, Depends(get_db)],
    client_ip: Annotated[str | None, Depends(get_client_ip)],
    current_user: Annotated[User, Depends(require_role(*READ_ROLES))],
    filters: Annotated[UserFilters, Query()],
) -> Page[UserRead]:
    scope = read_scope(db, current_user, filters.organization_id)
    users, next_cursor = list_users(db, filters, scope)

    audit_read(
        db=db,
        event_type=AuditEventType.USERS_VIEWED,
        message=f"Listed users with {filters.describe()}",
        user=current_user,
        scope=scope,
        shown=(user.organization_id for user in users),
        ip_address=client_ip,
    )

    return Page[UserRead].model_validate(
        {"items": users, "next_cursor": next_cursor},
        from_attributes=True,
    )


@router.get("/{user_id}", response_model=UserRead)
def read_user_by_id(
    user_id: int,
    db: Annotated[Session, Depends(get_db)],
    client_ip: Annotated[str | None, Depends(get_client_ip)],
    current_user: Annotated[User, Depends(require_role(*READ_ROLES))],
) -> User:
    target_user = _get_user_or_404(db, user_id, current_user)

    create_audit_log(
        db=db,
        ip_address=client_ip,
        user=current_user,
        target_user=target_user,
        event_type=AuditEventType.USERS_VIEWED,
        message=f"Viewed user details for user_id={target_user.id}",
    )

    return target_user


@router.get("/{user_id}/activity", response_model=Page[SecurityEventRead])
def read_user_activity(
    user_id: int,
    db: Annotated[Session, Depends(get_db)],
    client_ip: Annotated[str | None, Depends(get_client_ip)],
    current_user: Annotated[User, Depends(require_role(*READ_ROLES))],
    filters: Annotated[AccountActivityFilters, Query()],
) -> Page[SecurityEventRead]:
    """The security events about one account, the same set its owner sees in
    their own activity, with the operator details included."""
    target_user = _get_user_or_404(db, user_id, current_user)
    events, next_cursor = list_user_activity(db, target_user, filters)

    create_audit_log(
        db=db,
        ip_address=client_ip,
        user=current_user,
        target_user=target_user,
        event_type=AuditEventType.SECURITY_EVENTS_VIEWED,
        message=(
            f"Viewed activity of user_id={target_user.id} with {filters.describe()}"
        ),
    )

    return Page[SecurityEventRead].model_validate(
        {"items": events, "next_cursor": next_cursor},
        from_attributes=True,
    )


@router.patch("/{user_id}/role", response_model=UserRead)
def change_user_role(
    user_id: int,
    role_in: UserRoleUpdate,
    db: Annotated[Session, Depends(get_db)],
    client_ip: Annotated[str | None, Depends(get_client_ip)],
    current_user: Annotated[
        User,
        Depends(require_role(UserRole.OWNER)),
    ],
) -> User:
    target_user = _get_user_or_404(db, user_id, current_user)

    if target_user.id == current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Owners cannot change their own role",
        )

    if target_user.role == UserRole.OWNER:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Cannot change the role of an owner",
        )

    if role_in.role == UserRole.OWNER:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Cannot promote a user to owner",
        )

    return update_user_role(
        db=db,
        ip_address=client_ip,
        user=target_user,
        new_role=role_in.role,
        actor=current_user,
    )


def _ensure_can_contain_account(
    actor: User,
    target: User,
    *,
    self_detail: str,
    owner_detail: str,
) -> None:
    """Containment hierarchy for session revocation and locks: no one acts on
    their own account or on an owner. Any operator may contain an admin, since
    these actions are reversible and a compromised admin is the most dangerous
    case. Each action supplies its own error messages."""
    if target.id == actor.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=self_detail)

    if target.role == UserRole.OWNER:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=owner_detail)


def _ensure_can_manage_account(
    actor: User,
    target: User,
    *,
    self_detail: str,
    owner_detail: str,
    admin_detail: str,
) -> None:
    """Account management hierarchy for status changes: the containment rules,
    and only an owner acts on an admin."""
    _ensure_can_contain_account(
        actor, target, self_detail=self_detail, owner_detail=owner_detail
    )

    if actor.role == UserRole.ADMIN and target.role == UserRole.ADMIN:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=admin_detail)


@router.patch("/{user_id}/status", response_model=UserRead)
def change_user_status(
    user_id: int,
    status_in: UserStatusUpdate,
    db: Annotated[Session, Depends(get_db)],
    client_ip: Annotated[str | None, Depends(get_client_ip)],
    current_user: Annotated[
        User,
        Depends(require_role(UserRole.ADMIN, UserRole.OWNER)),
    ],
) -> User:
    target_user = _get_user_or_404(db, user_id, current_user)

    _ensure_can_manage_account(
        current_user,
        target_user,
        self_detail="Users cannot change their own status",
        owner_detail="Cannot change the status of an owner",
        admin_detail="Only an owner can change the status of an admin",
    )

    return update_user_status(
        db=db,
        ip_address=client_ip,
        user=target_user,
        is_active=status_in.is_active,
        actor=current_user,
    )


@router.post("/{user_id}/revoke-sessions", response_model=SessionsRevoked)
def revoke_user_sessions(
    user_id: int,
    revoke_in: SessionsRevokeRequest,
    db: Annotated[Session, Depends(get_db)],
    client_ip: Annotated[str | None, Depends(get_client_ip)],
    current_user: Annotated[User, Depends(require_role(*CONTAINMENT_ROLES))],
) -> SessionsRevoked:
    """Sign a user out everywhere, for example after a suspected compromise,
    without deactivating the account."""
    target_user = _get_user_or_404(db, user_id, current_user)

    _ensure_can_contain_account(
        current_user,
        target_user,
        self_detail="Use /auth/logout-all to revoke your own sessions",
        owner_detail="Cannot revoke the sessions of an owner",
    )

    revoked = revoke_all_user_sessions(
        db=db,
        user=target_user,
        actor=current_user,
        reason=revoke_in.reason,
        ip_address=client_ip,
    )
    return SessionsRevoked(revoked_sessions=revoked)


@router.post("/{user_id}/lock", response_model=UserRead)
def lock_user(
    user_id: int,
    lock_in: AccountLockRequest,
    db: Annotated[Session, Depends(get_db)],
    client_ip: Annotated[str | None, Depends(get_client_ip)],
    current_user: Annotated[User, Depends(require_role(*CONTAINMENT_ROLES))],
) -> User:
    """Refuse a user's logins for a limited time and sign them out everywhere,
    while a suspected compromise is investigated. The lock expires on its own;
    deactivation remains the lasting decision."""
    target_user = _get_user_or_404(db, user_id, current_user)

    _ensure_can_contain_account(
        current_user,
        target_user,
        self_detail="Users cannot lock their own account",
        owner_detail="Cannot lock an owner",
    )

    return lock_account(
        db=db,
        user=target_user,
        actor=current_user,
        duration_hours=lock_in.duration_hours,
        reason=lock_in.reason,
        ip_address=client_ip,
    )


@router.post("/{user_id}/unlock", response_model=UserRead)
def unlock_user(
    user_id: int,
    db: Annotated[Session, Depends(get_db)],
    client_ip: Annotated[str | None, Depends(get_client_ip)],
    current_user: Annotated[
        User,
        Depends(require_role(UserRole.ADMIN, UserRole.OWNER)),
    ],
) -> User:
    """Lift a lock before it expires. Analysts lock but do not unlock, so a
    lock is reviewed by someone else before access returns early."""
    target_user = _get_user_or_404(db, user_id, current_user)

    _ensure_can_contain_account(
        current_user,
        target_user,
        self_detail="Users cannot unlock their own account",
        owner_detail="Owners cannot be locked",
    )

    return unlock_account(
        db=db,
        user=target_user,
        actor=current_user,
        ip_address=client_ip,
    )


@router.post(
    "/{user_id}/password-reset",
    response_model=PasswordResetCreated,
    status_code=status.HTTP_201_CREATED,
)
def make_password_reset(
    user_id: int,
    reset_in: PasswordResetCreate,
    db: Annotated[Session, Depends(get_db)],
    client_ip: Annotated[str | None, Depends(get_client_ip)],
    current_user: Annotated[
        User,
        Depends(require_role(UserRole.ADMIN, UserRole.OWNER)),
    ],
) -> PasswordResetCreated:
    """A link for someone who forgot their password, to hand over yourself.
    The response holds its token, which is not shown again; a new link
    revokes the account's open one."""
    target_user = _get_user_or_404(db, user_id, current_user)

    _ensure_can_manage_account(
        current_user,
        target_user,
        self_detail="Change your own password from your account",
        owner_detail="The owner resets their password from the command line",
        admin_detail="Only an owner can reset the password of an admin",
    )

    reset, token = create_password_reset(
        db,
        target_user,
        current_user,
        reset_in.reason,
        ip_address=client_ip,
    )
    return PasswordResetCreated(
        prefix=reset.prefix, expires_at=reset.expires_at, token=token
    )


@router.post("/{user_id}/mfa-reset", response_model=SessionsRevoked)
def reset_user_mfa(
    user_id: int,
    reset_in: MfaResetRequest,
    db: Annotated[Session, Depends(get_db)],
    client_ip: Annotated[str | None, Depends(get_client_ip)],
    current_user: Annotated[
        User,
        Depends(require_role(UserRole.ADMIN, UserRole.OWNER)),
    ],
) -> SessionsRevoked:
    """Remove the second factor of someone who lost their phone and their
    recovery codes, and sign them out. A role that must have one sets it up
    again at the next sign-in."""
    target_user = _get_user_or_404(db, user_id, current_user)

    _ensure_can_manage_account(
        current_user,
        target_user,
        self_detail="Manage your own second factor from your account",
        owner_detail="The owner's second factor is reset from the command line",
        admin_detail="Only an owner can reset the second factor of an admin",
    )
    if not target_user.mfa_enabled:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="This account has no second factor",
        )

    revoked = reset_mfa(
        db, target_user, current_user, reset_in.reason, ip_address=client_ip
    )
    return SessionsRevoked(revoked_sessions=revoked)
