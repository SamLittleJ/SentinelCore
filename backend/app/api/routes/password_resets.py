from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import get_client_ip, get_system_db
from app.schemas.password import (
    PasswordResetAccept,
    PasswordResetLookup,
    PasswordResetPreview,
)
from app.services.password_service import (
    find_open_password_reset,
    use_password_reset,
)

# For the person who forgot their password, who cannot sign in.
public_router = APIRouter(prefix="/auth/password-resets", tags=["password-resets"])

# Unknown, wrong, used, revoked or expired: the same answer for each, so a
# token cannot be probed for which of these it is.
RESET_NOT_VALID = HTTPException(
    status_code=status.HTTP_404_NOT_FOUND,
    detail="This password reset link is not valid. Ask for a new one.",
)


@public_router.post("/preview", response_model=PasswordResetPreview)
def preview_password_reset(
    lookup: PasswordResetLookup,
    db: Annotated[Session, Depends(get_system_db)],
) -> PasswordResetPreview:
    """The email a reset link is for, before the new password is chosen."""
    found = find_open_password_reset(db, lookup.token)
    if found is None:
        raise RESET_NOT_VALID
    reset, target = found
    return PasswordResetPreview(email=target.email, expires_at=reset.expires_at)


@public_router.post("/accept", status_code=status.HTTP_204_NO_CONTENT)
def accept_password_reset(
    acceptance: PasswordResetAccept,
    db: Annotated[Session, Depends(get_system_db)],
    client_ip: Annotated[str | None, Depends(get_client_ip)],
) -> None:
    """Set the new password the person chose. It does not sign them in: they
    sign in next, as every time, second factor included."""
    found = find_open_password_reset(db, acceptance.token, for_update=True)
    if found is None:
        db.rollback()  # Releases the lock, if a row was found.
        raise RESET_NOT_VALID
    reset, target = found
    use_password_reset(db, reset, target, acceptance.password, client_ip)
