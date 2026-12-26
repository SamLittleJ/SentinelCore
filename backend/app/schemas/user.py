import uuid
from datetime import datetime
from typing import Annotated

from pydantic import (
    AfterValidator,
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
    StrictBool,
    StringConstraints,
)

from app.models.user import UserRole
from app.schemas.organization import OrganizationBrief
from app.schemas.pagination import CursorPageFilters

USERNAME_MIN_LENGTH = 3
USERNAME_MAX_LENGTH = 50  # matches users.username String(50)
PASSWORD_MIN_LENGTH = 12
# Caps the work spent hashing a single request; well above any real password.
PASSWORD_MAX_LENGTH = 128

# Usernames are stored lowercase so "Admin" and "admin" cannot coexist.
Username = Annotated[
    str,
    StringConstraints(
        to_lower=True,
        min_length=USERNAME_MIN_LENGTH,
        max_length=USERNAME_MAX_LENGTH,
        pattern=r"^[A-Za-z0-9_.-]+$",
    ),
]

# Emails are stored lowercase so lookups and uniqueness ignore case.
NormalizedEmail = Annotated[EmailStr, AfterValidator(str.lower)]

NewPassword = Annotated[
    str,
    StringConstraints(min_length=PASSWORD_MIN_LENGTH, max_length=PASSWORD_MAX_LENGTH),
]

# No minimum at login: accounts created before the policy must still sign in.
LoginPassword = Annotated[str, StringConstraints(max_length=PASSWORD_MAX_LENGTH)]


class UserCreate(BaseModel):
    username: Username
    email: NormalizedEmail
    password: NewPassword


class UserRead(BaseModel):
    id: int
    username: str
    email: EmailStr
    role: str
    # None for the platform owner.
    organization_id: int | None
    is_active: bool
    mfa_enabled: bool
    # Set while an operator's lock is in force or after it expired; compare
    # with the current time to know whether the account is locked now.
    locked_until: datetime | None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class CurrentUserRead(UserRead):
    """The signed-in account, with its organization's name for the console;
    None for the platform owner."""

    organization: OrganizationBrief | None


class UserLogin(BaseModel):
    email: NormalizedEmail
    password: LoginPassword


class Token(BaseModel):
    access_token: str
    token_type: str
    # Seconds until the token expires, as in the OAuth2 token response.
    expires_in: int


class SessionRead(BaseModel):
    id: uuid.UUID
    created_at: datetime
    expires_at: datetime
    ip_address: str | None
    user_agent: str | None
    # True for the session of the token used in the request.
    current: bool


class UserRoleUpdate(BaseModel):
    role: UserRole


class UserStatusUpdate(BaseModel):
    is_active: StrictBool


class SessionsRevoked(BaseModel):
    revoked_sessions: int


# Why an operator contained an account, kept in the audit log and the
# security event.
ContainmentReason = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=3, max_length=500)
]

ACCOUNT_LOCK_MAX_HOURS = 7 * 24


class SessionsRevokeRequest(BaseModel):
    reason: ContainmentReason


class AccountLockRequest(BaseModel):
    duration_hours: Annotated[int, Field(ge=1, le=ACCOUNT_LOCK_MAX_HOURS)]
    reason: ContainmentReason


class UserFilters(CursorPageFilters):
    """Query filters for the organization's user list."""

    # Case-insensitive substring of the email or username, which are both
    # stored lowercase.
    q: (
        Annotated[
            str,
            StringConstraints(
                strip_whitespace=True, to_lower=True, min_length=1, max_length=255
            ),
        ]
        | None
    ) = None
    role: list[UserRole] = []
    is_active: bool | None = None
    # Whether an operator's lock is in force now.
    locked: bool | None = None
    # The platform owner's alone: one organization instead of all of them.
    organization_id: int | None = None
