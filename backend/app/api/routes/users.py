import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.api.deps import (
    get_client_ip,
    get_current_session,
    get_current_user,
    get_db,
    get_user_agent,
)
from app.api.routes.auth import too_many_login_attempts
from app.models.audit_log import AuditEventType
from app.models.organization import Organization
from app.models.user import User
from app.models.user_session import UserSession
from app.schemas.organization import OrganizationBrief
from app.schemas.pagination import Page
from app.schemas.password import PasswordChange, PasswordChanged
from app.schemas.security_event import AccountActivityFilters, MyActivityRead
from app.schemas.user import (
    CurrentUserRead,
    SessionRead,
    SessionsRevoked,
    UserRead,
)
from app.services.audit_service import create_audit_log
from app.services.login_protection_service import get_lockout_seconds_remaining
from app.services.password_service import WrongCurrentPassword, change_password
from app.services.security_event_service import (
    list_user_activity,
)
from app.services.session_service import (
    get_active_session,
    list_active_sessions,
    revoke_session,
    stage_revoke_all_sessions,
)

router = APIRouter(prefix="/users", tags=["users"])


@router.get("/me", response_model=CurrentUserRead)
def read_current_user(
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> CurrentUserRead:
    # The session is already limited to the reader's organization, so this
    # can only find their own.
    organization = (
        db.get(Organization, current_user.organization_id)
        if current_user.organization_id is not None
        else None
    )
    return CurrentUserRead(
        **UserRead.model_validate(current_user).model_dump(),
        organization=(
            OrganizationBrief.model_validate(organization) if organization else None
        ),
    )


@router.get("/me/sessions", response_model=list[SessionRead])
def read_my_sessions(
    db: Annotated[Session, Depends(get_db)],
    current_session: Annotated[UserSession, Depends(get_current_session)],
) -> list[SessionRead]:
    sessions = list_active_sessions(db, current_session.user_id)
    return [
        SessionRead(
            id=session.id,
            created_at=session.created_at,
            expires_at=session.expires_at,
            ip_address=session.ip_address,
            user_agent=session.user_agent,
            current=session.id == current_session.id,
        )
        for session in sessions
    ]


@router.delete("/me/sessions", response_model=SessionsRevoked)
def revoke_my_other_sessions(
    db: Annotated[Session, Depends(get_db)],
    current_session: Annotated[UserSession, Depends(get_current_session)],
    current_user: Annotated[User, Depends(get_current_user)],
    client_ip: Annotated[str | None, Depends(get_client_ip)],
) -> SessionsRevoked:
    """Sign out every other device; the session making the request stays
    active. /auth/logout-all ends this one too."""
    revoked = stage_revoke_all_sessions(
        db, current_user.id, keep_session_id=current_session.id
    )
    db.commit()

    create_audit_log(
        db=db,
        event_type=AuditEventType.OTHER_SESSIONS_REVOKED,
        user=current_user,
        ip_address=client_ip,
        message=f"User revoked {revoked} other session(s)",
    )
    return SessionsRevoked(revoked_sessions=revoked)


@router.delete("/me/sessions/{session_id}", status_code=status.HTTP_204_NO_CONTENT)
def revoke_my_session(
    session_id: uuid.UUID,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
    client_ip: Annotated[str | None, Depends(get_client_ip)],
) -> None:
    session = get_active_session(db, session_id)
    # Another user's session answers like a missing one, so session ids
    # belonging to others cannot be confirmed.
    if session is None or session.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Session not found",
        )

    revoke_session(db, session)

    create_audit_log(
        db=db,
        event_type=AuditEventType.SESSION_REVOKED,
        user=current_user,
        ip_address=client_ip,
        message=f"User revoked session_id={session.id}",
    )


@router.post("/me/password", response_model=PasswordChanged)
def change_my_password(
    password_in: PasswordChange,
    db: Annotated[Session, Depends(get_db)],
    current_session: Annotated[UserSession, Depends(get_current_session)],
    current_user: Annotated[User, Depends(get_current_user)],
    client_ip: Annotated[str | None, Depends(get_client_ip)],
    user_agent: Annotated[str | None, Depends(get_user_agent)],
) -> PasswordChanged:
    """Change your own password with the current one; every other session is
    signed out. A wrong current password counts toward the sign-in lockout,
    and while the email is locked out no attempt is checked at all."""
    lockout_seconds = get_lockout_seconds_remaining(db, current_user.email)
    if lockout_seconds:
        raise too_many_login_attempts(lockout_seconds)
    if password_in.new_password == password_in.current_password:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="The new password must differ from the current one",
        )
    try:
        revoked = change_password(
            db,
            current_user,
            password_in.current_password,
            password_in.new_password,
            keep_session_id=current_session.id,
            ip_address=client_ip,
            user_agent=user_agent,
        )
    except WrongCurrentPassword as exc:
        if exc.lockout_seconds:
            raise too_many_login_attempts(exc.lockout_seconds) from exc
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="The current password is not correct",
        ) from exc
    return PasswordChanged(revoked_sessions=revoked)


@router.get("/me/activity", response_model=Page[MyActivityRead])
def read_my_activity(
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
    filters: Annotated[AccountActivityFilters, Query()],
) -> Page[MyActivityRead]:
    # Not audited: reading your own history exposes no one else's data, and
    # a record per page view would bury the entries worth reviewing.
    events, next_cursor = list_user_activity(db, current_user, filters)
    return Page[MyActivityRead](
        items=[MyActivityRead.for_reader(event, current_user) for event in events],
        next_cursor=next_cursor,
    )
