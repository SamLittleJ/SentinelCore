from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Index, Integer, String, func, text
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class PasswordReset(Base):
    """A link an admin or the owner makes for someone who forgot their
    password; there is no email to send one by. The person opens it and picks
    a new password, so the operator never knows it.

    Only a hash of the token's secret is stored. The link works once, until
    `expires_at`; a new link for the same account revokes the open one.
    """

    __tablename__ = "password_resets"
    __table_args__ = (
        Index(
            "ix_password_resets_open_user",
            "user_id",
            unique=True,
            postgresql_where=text("used_at IS NULL AND revoked_at IS NULL"),
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    # Finds the link from its token; safe to show and log.
    prefix: Mapped[str] = mapped_column(String(16), unique=True, nullable=False)
    # SHA-256 of the secret part, hex encoded.
    secret_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)
    # The account's; the owner, who has none, resets from the command line.
    organization_id: Mapped[int] = mapped_column(
        ForeignKey("organizations.id"), nullable=False, index=True
    )
    created_by_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    expires_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    used_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    revoked_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
