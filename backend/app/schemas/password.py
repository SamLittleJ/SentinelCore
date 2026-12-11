from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, ConfigDict, StringConstraints

from app.schemas.user import ContainmentReason, LoginPassword, NewPassword

# Well above a real token (about 60 characters); caps the work per request.
PasswordResetToken = Annotated[str, StringConstraints(min_length=1, max_length=200)]


class PasswordChange(BaseModel):
    model_config = ConfigDict(extra="forbid")

    # No minimum: a password set before the policy must still be accepted.
    current_password: LoginPassword
    new_password: NewPassword


class PasswordChanged(BaseModel):
    # The account's other sessions, signed out by the change.
    revoked_sessions: int


class PasswordResetCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    reason: ContainmentReason


class PasswordResetCreated(BaseModel):
    prefix: str
    expires_at: datetime
    # The full token, returned only here; only its hash is stored.
    token: str


class PasswordResetLookup(BaseModel):
    """The token travels in the body, never in the URL, so it stays out of
    access logs."""

    model_config = ConfigDict(extra="forbid")

    token: PasswordResetToken


class PasswordResetPreview(BaseModel):
    """What the person sees before choosing a new password."""

    email: str
    expires_at: datetime


class PasswordResetAccept(PasswordResetLookup):
    password: NewPassword
