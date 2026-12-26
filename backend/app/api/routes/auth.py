from collections.abc import Callable
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Response, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.security import OAuth2PasswordRequestForm
from pydantic import ValidationError
from sqlalchemy.orm import Session

from app.api.cookies import clear_auth_cookies, set_auth_cookies
from app.api.deps import (
    ACCOUNT_LOCKED_DETAIL,
    get_client_ip,
    get_current_session,
    get_current_user,
    get_db,
    get_system_db,
    get_user_agent,
)
from app.core.config import settings
from app.core.security import create_access_token
from app.core.totp import base32, provisioning_uri
from app.models.audit_log import AuditEventType
from app.models.mfa import MfaPurpose
from app.models.security_event import SecurityEventType, SecuritySeverity
from app.models.user import User
from app.models.user_session import UserSession
from app.schemas.mfa import MfaAnswer, MfaChallengeRead, MfaSetup, MfaSignedIn
from app.schemas.user import Token, UserLogin
from app.services.audit_service import create_audit_log
from app.services.login_protection_service import (
    get_lockout_seconds_remaining,
    lock_if_too_many_failures,
)
from app.services.mfa_service import (
    IssuedChallenge,
    WrongCode,
    answer_challenge,
    find_challenge,
    must_have_mfa,
    open_challenge,
)
from app.services.security_event_service import create_security_event
from app.services.session_service import (
    create_session,
    revoke_session,
    stage_revoke_all_sessions,
)
from app.services.sign_in_limit_service import (
    address_key,
    give_back,
    limit_address,
    refuse_attempt,
    take_attempt,
)
from app.services.user_service import (
    authenticate_user,
    is_account_locked,
    may_sign_in,
)

router = APIRouter(prefix="/auth", tags=["auth"])

SIGN_IN_PURPOSES = frozenset({MfaPurpose.BROWSER_SIGN_IN, MfaPurpose.TOKEN_SIGN_IN})
# Unknown, used, expired or out of attempts: the same answer for each.
CHALLENGE_NOT_VALID = HTTPException(
    status_code=status.HTTP_404_NOT_FOUND,
    detail="This step is no longer valid. Start again.",
)


def too_many_login_attempts(retry_after_seconds: int) -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_429_TOO_MANY_REQUESTS,
        detail="Too many failed login attempts. Try again later.",
        headers={"Retry-After": str(retry_after_seconds)},
    )


def _limited[T](db: Session, client_ip: str | None, sign_in: Callable[[], T]) -> T:
    """Run one step of a sign-in under the address's limit on failures.

    The limit comes first, before the email's lockout and the password or
    code, and answers as the lockout does, so a refused attempt learns
    nothing and writes no event.
    """
    address = address_key(client_ip)
    attempt = take_attempt(db, address)
    if attempt.retry_after:
        refuse_attempt(address)
        raise too_many_login_attempts(attempt.retry_after)

    try:
        result = sign_in()
    except HTTPException:
        if attempt.took_last:
            limit_address(db, address, client_ip)
        raise

    give_back(db, address)
    return result


def _refuse_locked_out(
    db: Session, email: str, client_ip: str | None, user_agent: str | None
) -> None:
    """A locked email is rejected before the password or code is checked, so
    guesses made during the lockout reveal nothing."""
    lockout_seconds = get_lockout_seconds_remaining(db, email)
    if lockout_seconds:
        _record(
            db,
            AuditEventType.LOGIN_BLOCKED,
            SecurityEventType.LOGIN_BLOCKED,
            SecuritySeverity.WARN,
            f"Login blocked for locked email: {email}",
            email,
            None,
            client_ip,
            user_agent,
        )
        raise too_many_login_attempts(lockout_seconds)


def _record(
    db: Session,
    audit_type: AuditEventType,
    event_type: SecurityEventType,
    severity: SecuritySeverity,
    message: str,
    email: str,
    user: User | None,
    client_ip: str | None,
    user_agent: str | None,
) -> None:
    """One outcome of a sign-in, in the audit log and as a security event,
    with the same message."""
    create_audit_log(
        db=db,
        event_type=audit_type,
        user=user,
        email=email,
        ip_address=client_ip,
        message=message,
    )
    create_security_event(
        db=db,
        event_type=event_type,
        severity=severity,
        user=user,
        email=email,
        ip_address=client_ip,
        user_agent=user_agent,
        message=message,
    )


def _check_password(
    db: Session,
    user_in: UserLogin,
    client_ip: str | None,
    user_agent: str | None,
) -> User:
    """The account `user_in` signs in to; every refusal is an HTTPException."""
    email = user_in.email

    def record(
        audit_type: AuditEventType,
        event_type: SecurityEventType,
        message: str,
        user: User | None,
    ) -> None:
        _record(
            db,
            audit_type,
            event_type,
            SecuritySeverity.WARN,
            message,
            email,
            user,
            client_ip,
            user_agent,
        )

    _refuse_locked_out(db, email, client_ip, user_agent)

    user = authenticate_user(db, email, user_in.password)
    if user is None or not may_sign_in(db, user):
        if user is None:
            message = f"Failed login attempt for email: {email}"
        elif not user.is_active:
            message = f"Login attempt for inactive user: {email}"
        else:
            message = f"Login attempt for a member of a suspended organization: {email}"

        record(
            AuditEventType.LOGIN_FAILED,
            SecurityEventType.LOGIN_FAILED,
            message,
            user,
        )

        lockout_seconds = lock_if_too_many_failures(db, email, user, client_ip)
        if lockout_seconds:
            raise too_many_login_attempts(lockout_seconds)

        if user is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid email or password",
            )

        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Inactive user",
        )

    # Checked after the password, like the inactive status, so only someone
    # who knows it learns that the account is locked. The response does not
    # say when the lock ends: during a suspected compromise that someone may
    # be the attacker.
    if is_account_locked(db, user):
        record(
            AuditEventType.LOGIN_BLOCKED,
            SecurityEventType.LOGIN_BLOCKED,
            f"Login with valid password blocked for locked user: {email}",
            user,
        )
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=ACCOUNT_LOCKED_DETAIL,
        )

    return user


def _open_session(
    db: Session, user: User, client_ip: str | None, user_agent: str | None
) -> tuple[Token, UserSession]:
    """The end of a sign-in, once every factor the account needs is right."""
    _record(
        db,
        AuditEventType.LOGIN_SUCCESS,
        SecurityEventType.LOGIN_SUCCESS,
        SecuritySeverity.INFO,
        f"Successful login for user: {user.email}",
        user.email,
        user,
        client_ip,
        user_agent,
    )

    session = create_session(db, user, client_ip, user_agent)
    access_token = create_access_token(
        user_id=user.id,
        session_id=session.id,
        issued_at=session.created_at,
        expires_at=session.expires_at,
    )

    token = Token(
        access_token=access_token,
        # OAuth2 token type, not a password or secret.
        token_type="bearer",  # nosec B106
        expires_in=settings.access_token_expire_minutes * 60,
    )
    return token, session


def challenge_read(challenge: IssuedChallenge, user: User) -> MfaChallengeRead:
    setup = None
    if challenge.secret is not None:
        setup = MfaSetup(
            secret=base32(challenge.secret),
            otpauth_uri=provisioning_uri(challenge.secret, user.email),
        )
    return MfaChallengeRead(
        status="mfa_enrollment_required" if setup else "mfa_required",
        challenge_token=challenge.token,
        expires_in=settings.mfa_challenge_minutes * 60,
        setup=setup,
    )


def _log_in(
    db: Session,
    user_in: UserLogin,
    purpose: MfaPurpose,
    client_ip: str | None,
    user_agent: str | None,
) -> tuple[Token, UserSession] | MfaChallengeRead:
    """The first step of a sign-in, shared by the JSON endpoints: the
    password, then a session, or a challenge for the account's second
    factor. Nothing is recorded as a sign-in until the code is right."""

    def sign_in() -> tuple[Token, UserSession] | MfaChallengeRead:
        user = _check_password(db, user_in, client_ip, user_agent)
        if user.mfa_enabled or must_have_mfa(user):
            return challenge_read(open_challenge(db, user, purpose), user)
        return _open_session(db, user, client_ip, user_agent)

    return _limited(db, client_ip, sign_in)


@router.post("/login", response_model=Token | MfaChallengeRead)
def login_user(
    user_in: UserLogin,
    db: Annotated[Session, Depends(get_system_db)],
    client_ip: Annotated[str | None, Depends(get_client_ip)],
    user_agent: Annotated[str | None, Depends(get_user_agent)],
) -> Token | MfaChallengeRead:
    result = _log_in(db, user_in, MfaPurpose.TOKEN_SIGN_IN, client_ip, user_agent)
    return result if isinstance(result, MfaChallengeRead) else result[0]


@router.post(
    "/session",
    status_code=status.HTTP_204_NO_CONTENT,
    responses={status.HTTP_200_OK: {"model": MfaChallengeRead}},
)
def create_browser_session(
    user_in: UserLogin,
    db: Annotated[Session, Depends(get_system_db)],
    client_ip: Annotated[str | None, Depends(get_client_ip)],
    user_agent: Annotated[str | None, Depends(get_user_agent)],
) -> Response:
    """Browser login: the token is set as an httpOnly cookie and never
    appears in the response body. 200 means the account's second factor is
    still needed, at /auth/mfa.

    Only JSON bodies are accepted, so another site cannot submit this login
    with an HTML form (login CSRF).
    """
    result = _log_in(db, user_in, MfaPurpose.BROWSER_SIGN_IN, client_ip, user_agent)
    if isinstance(result, MfaChallengeRead):
        return JSONResponse(result.model_dump())
    token, session = result
    response = Response(status_code=status.HTTP_204_NO_CONTENT)
    set_auth_cookies(response, token.access_token, session.id, token.expires_in)
    return response


@router.post("/mfa", response_model=MfaSignedIn)
def answer_mfa_challenge(
    answer: MfaAnswer,
    response: Response,
    db: Annotated[Session, Depends(get_system_db)],
    client_ip: Annotated[str | None, Depends(get_client_ip)],
    user_agent: Annotated[str | None, Depends(get_user_agent)],
) -> MfaSignedIn:
    """The second step of a sign-in: a code from the authenticator app, or a
    recovery code. It ends as the first step began, with a cookie or with the
    token in the body."""

    def sign_in() -> MfaSignedIn:
        found = find_challenge(db, answer.challenge_token, SIGN_IN_PURPOSES)
        if found is None:
            db.rollback()  # Releases the locks, if a row was found.
            raise CHALLENGE_NOT_VALID
        challenge, user = found
        _refuse_locked_out(db, user.email, client_ip, user_agent)
        in_browser = challenge.purpose == MfaPurpose.BROWSER_SIGN_IN
        try:
            recovery_codes = answer_challenge(
                db, challenge, user, answer.code, client_ip, user_agent
            )
        except WrongCode as exc:
            if exc.lockout_seconds:
                raise too_many_login_attempts(exc.lockout_seconds) from exc
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="The code is wrong or was already used",
            ) from exc

        token, session = _open_session(db, user, client_ip, user_agent)
        if in_browser:
            set_auth_cookies(response, token.access_token, session.id, token.expires_in)
        return MfaSignedIn(
            token=None if in_browser else token, recovery_codes=recovery_codes
        )

    return _limited(db, client_ip, sign_in)


@router.post("/token", response_model=Token)
def login_for_access_token(
    form: Annotated[OAuth2PasswordRequestForm, Depends()],
    db: Annotated[Session, Depends(get_system_db)],
    client_ip: Annotated[str | None, Depends(get_client_ip)],
    user_agent: Annotated[str | None, Depends(get_user_agent)],
) -> Token:
    """OAuth2 password flow, used by the Authorize button in Swagger UI.

    The form's `username` field carries the email address. The flow has no
    second step, so an account with a second factor is refused here.
    """
    try:
        user_in = UserLogin(email=form.username, password=form.password)
    except ValidationError as exc:
        raise RequestValidationError(exc.errors()) from exc

    result = _log_in(db, user_in, MfaPurpose.TOKEN_SIGN_IN, client_ip, user_agent)
    if isinstance(result, MfaChallengeRead):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="This account needs a second factor: use /auth/login, "
            "then /auth/mfa",
        )
    return result[0]


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(
    response: Response,
    db: Annotated[Session, Depends(get_db)],
    session: Annotated[UserSession, Depends(get_current_session)],
    current_user: Annotated[User, Depends(get_current_user)],
    client_ip: Annotated[str | None, Depends(get_client_ip)],
) -> None:
    """Revoke the session of the token used for this request."""
    revoke_session(db, session)
    clear_auth_cookies(response)

    create_audit_log(
        db=db,
        event_type=AuditEventType.SESSION_REVOKED,
        user=current_user,
        ip_address=client_ip,
        message=f"User logged out, session_id={session.id}",
    )


@router.post("/logout-all", status_code=status.HTTP_204_NO_CONTENT)
def logout_all(
    response: Response,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
    client_ip: Annotated[str | None, Depends(get_client_ip)],
) -> None:
    """Revoke every active session of the current user, this one included."""
    stage_revoke_all_sessions(db, current_user.id)
    db.commit()
    clear_auth_cookies(response)

    create_audit_log(
        db=db,
        event_type=AuditEventType.ALL_SESSIONS_REVOKED,
        user=current_user,
        ip_address=client_ip,
        message="User logged out of all sessions",
    )
