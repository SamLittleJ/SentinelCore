"""The second factor's records; the account's own authenticator secret is on
its row in `users`."""

from datetime import datetime
from enum import StrEnum

from sqlalchemy import DateTime, Enum, ForeignKey, Integer, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class MfaPurpose(StrEnum):
    """What a right code leads to. A sign-in keeps the way it began, so one
    started for a browser never gives its access token to a script, nor the
    other way round."""

    BROWSER_SIGN_IN = "browser_sign_in"
    TOKEN_SIGN_IN = "token_sign_in"  # nosec B105
    # Someone already signed in turns MFA on in their account.
    ENROLLMENT = "enrollment"


class MfaChallenge(Base):
    """A step that waits for a code: a sign-in whose password was right, or an
    authenticator app about to be set up. Only a hash of its token's secret is
    stored; it works once, for a few minutes."""

    __tablename__ = "mfa_challenges"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    prefix: Mapped[str] = mapped_column(String(16), unique=True, nullable=False)
    # SHA-256 of the secret part, hex encoded.
    secret_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    purpose: Mapped[MfaPurpose] = mapped_column(
        Enum(MfaPurpose, name="mfa_purposes"), nullable=False
    )
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id"), nullable=False, index=True
    )
    # The account's; empty for the platform owner.
    organization_id: Mapped[int | None] = mapped_column(
        ForeignKey("organizations.id"), nullable=True, index=True
    )
    # The authenticator secret to be confirmed by its first code, encrypted;
    # empty when the account already has one.
    pending_secret: Mapped[str | None] = mapped_column(String(255), nullable=True)
    failed_attempts: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    expires_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, index=True
    )


class MfaRecoveryCode(Base):
    """A code that stands in once for the authenticator app, for a lost
    phone. Only its hash is stored; the codes are shown once."""

    __tablename__ = "mfa_recovery_codes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id"), nullable=False, index=True
    )
    organization_id: Mapped[int | None] = mapped_column(
        ForeignKey("organizations.id"), nullable=True, index=True
    )
    code_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    used_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
