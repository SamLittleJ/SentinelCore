from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, StringConstraints

from app.schemas.user import ContainmentReason, LoginPassword, Token

# Room for a recovery code with its dashes and stray spaces; caps the work.
MfaCode = Annotated[str, StringConstraints(min_length=1, max_length=40)]
ChallengeToken = Annotated[str, StringConstraints(min_length=1, max_length=200)]


class MfaSetup(BaseModel):
    """What an authenticator app needs, returned only here."""

    # Base32, to type by hand.
    secret: str
    # For the QR code.
    otpauth_uri: str


class MfaChallengeRead(BaseModel):
    """The password was right; a code finishes the sign-in, at /auth/mfa."""

    status: Literal["mfa_required", "mfa_enrollment_required"]
    challenge_token: str
    # Seconds until the challenge expires.
    expires_in: int
    # With mfa_enrollment_required: the app to set up, whose first code
    # answers the challenge.
    setup: MfaSetup | None = None


class MfaAnswer(BaseModel):
    model_config = ConfigDict(extra="forbid")

    challenge_token: ChallengeToken
    # From the authenticator app, or a recovery code.
    code: MfaCode


class RecoveryCodes(BaseModel):
    # Returned only when they are made; only their hashes are stored.
    recovery_codes: list[str]


class MfaSignedIn(BaseModel):
    # None for a browser, which gets it as an httpOnly cookie instead.
    token: Token | None
    # When this sign-in set up the second factor.
    recovery_codes: list[str] | None


class MfaStatus(BaseModel):
    enabled: bool
    # The account's role must have a second factor, so it cannot turn it off.
    required: bool
    recovery_codes_left: int


class MfaEnrollmentStart(BaseModel):
    model_config = ConfigDict(extra="forbid")

    current_password: LoginPassword


class MfaConfirmation(MfaEnrollmentStart):
    code: MfaCode


class MfaResetRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    reason: ContainmentReason
