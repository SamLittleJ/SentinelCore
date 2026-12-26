"""add the second factor

Revision ID: b3f1c08e7d25
Revises: 7c2e5b9d41a8
Create Date: 2026-12-25 12:00:00.000000

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "b3f1c08e7d25"
down_revision: str | Sequence[str] | None = "7c2e5b9d41a8"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

# As in 5d1a3c7e9b20: the API's role, and the rows a transaction may see.
APP_ROLE = "sentinelcore_app"
EVERYTHING = "current_setting('sentinelcore.everything', true) = 'on'"
ORGANIZATION = (
    "nullif(current_setting('sentinelcore.organization_id', true), '')::integer"
)
POLICY = "organization_boundary"
TABLES = ("mfa_challenges", "mfa_recovery_codes")

# SQLAlchemy stores enum member names, so the database values are uppercase.
NEW_VALUES = (
    "MFA_ENABLED",
    "MFA_DISABLED",
    "MFA_RESET",
    "MFA_CODE_FAILED",
    "RECOVERY_CODE_USED",
    "RECOVERY_CODES_REGENERATED",
)
NEW_ALERTS = ("MFA_CODE_FAILURES_DETECTED", "MFA_RESET_DETECTED")
SECURITY_OLD_VALUES = (
    "USER_REGISTERED",
    "LOGIN_SUCCESS",
    "LOGIN_FAILED",
    "ADMIN_ACCESS",
    "USER_ROLE_CHANGED",
    "USER_ACTIVATED",
    "USER_DEACTIVATED",
    "BRUTE_FORCE_DETECTED",
    "LOGIN_BLOCKED",
    "USER_SESSIONS_REVOKED",
    "ACCOUNT_LOCKED",
    "ACCOUNT_UNLOCKED",
    "API_KEY_CREATED",
    "API_KEY_REVOKED",
    "INVITATION_CREATED",
    "INVITATION_REVOKED",
    "ORGANIZATION_CREATED",
    "ORGANIZATION_RENAMED",
    "ORGANIZATION_SUSPENDED",
    "ORGANIZATION_REACTIVATED",
    "LOGIN_ADDRESS_LIMITED",
    "PASSWORD_SPRAY_DETECTED",
    "DORMANT_ACCOUNT_LOGIN",
    "PRIVILEGED_ROLE_GRANTED",
    "UNFAMILIAR_SIGN_IN",
    "API_KEY_VOLUME_SPIKE",
    "CROSS_ORGANIZATION_SPRAY_DETECTED",
    "AUDIT_CHAIN_BROKEN",
    "CONTAINER_SHELL_DETECTED",
    "SENSITIVE_FILE_READ",
    "CONTAINER_NETWORK_TOOL",
    "PASSWORD_CHANGED",
    "PASSWORD_RESET_CREATED",
    "PASSWORD_RESET",
)
AUDIT_OLD_VALUES = (
    "USER_REGISTERED",
    "LOGIN_SUCCESS",
    "LOGIN_FAILED",
    "ADMIN_ENDPOINT_ACCESSED",
    "USER_ROLE_CHANGED",
    "USER_ACTIVATED",
    "USER_DEACTIVATED",
    "LOGIN_LOCKED",
    "LOGIN_BLOCKED",
    "AUDIT_LOGS_VIEWED",
    "SECURITY_EVENTS_VIEWED",
    "SESSION_REVOKED",
    "ALL_SESSIONS_REVOKED",
    "OTHER_SESSIONS_REVOKED",
    "USERS_VIEWED",
    "ACCOUNT_LOCKED",
    "ACCOUNT_UNLOCKED",
    "API_KEY_CREATED",
    "API_KEY_REVOKED",
    "API_KEYS_VIEWED",
    "INVITATION_CREATED",
    "INVITATION_REVOKED",
    "INVITATIONS_VIEWED",
    "ORGANIZATION_CREATED",
    "ORGANIZATION_RENAMED",
    "ORGANIZATION_SUSPENDED",
    "ORGANIZATION_REACTIVATED",
    "ORGANIZATIONS_VIEWED",
    "LOGIN_ADDRESS_LIMITED",
    "PASSWORD_CHANGED",
    "PASSWORD_RESET_CREATED",
    "PASSWORD_RESET",
)


def upgrade() -> None:
    """Upgrade schema."""
    for value in NEW_VALUES + NEW_ALERTS:
        op.execute(f"ALTER TYPE security_event_types ADD VALUE IF NOT EXISTS '{value}'")
    for value in NEW_VALUES:
        op.execute(f"ALTER TYPE audit_event_types ADD VALUE IF NOT EXISTS '{value}'")

    op.add_column("users", sa.Column("mfa_secret", sa.String(length=255)))
    op.add_column("users", sa.Column("mfa_last_step", sa.BigInteger()))

    op.create_table(
        "mfa_challenges",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("prefix", sa.String(length=16), nullable=False),
        sa.Column("secret_hash", sa.String(length=64), nullable=False),
        sa.Column(
            "purpose",
            sa.Enum(
                "BROWSER_SIGN_IN", "TOKEN_SIGN_IN", "ENROLLMENT", name="mfa_purposes"
            ),
            nullable=False,
        ),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("organization_id", sa.Integer(), nullable=True),
        sa.Column("pending_secret", sa.String(length=255), nullable=True),
        sa.Column("failed_attempts", sa.Integer(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["organization_id"], ["organizations.id"]),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("prefix"),
    )
    op.create_index(
        op.f("ix_mfa_challenges_expires_at"), "mfa_challenges", ["expires_at"]
    )
    op.create_table(
        "mfa_recovery_codes",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("organization_id", sa.Integer(), nullable=True),
        sa.Column("code_hash", sa.String(length=64), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("used_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["organization_id"], ["organizations.id"]),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    for table in TABLES:
        for column in ("organization_id", "user_id"):
            op.create_index(op.f(f"ix_{table}_{column}"), table, [column])
        # Unlike invitations, used challenges and replaced codes are deleted:
        # the events keep the history.
        op.execute(f"GRANT SELECT, INSERT, UPDATE, DELETE ON {table} TO {APP_ROLE}")
        op.execute(f"GRANT USAGE ON SEQUENCE {table}_id_seq TO {APP_ROLE}")
        op.execute(f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY")
        op.execute(
            f"CREATE POLICY {POLICY} ON {table} "
            f"USING ({EVERYTHING} OR organization_id = {ORGANIZATION})"
        )


def downgrade() -> None:
    """Downgrade schema.

    Everyone's second factor is removed with its columns and tables. The enum
    types are recreated without the new values, as in 7c2e5b9d41a8: security
    events of those types are deleted, and the downgrade stops if any audit
    record has one, since each is sealed into its organization's chain.
    """
    new_values_sql = ", ".join(f"'{value}'" for value in NEW_VALUES + NEW_ALERTS)
    sealed = op.get_bind().scalar(
        sa.text(
            "SELECT count(*) FROM audit_logs "
            f"WHERE event_type::text IN ({new_values_sql})"
        )
    )
    if sealed:
        raise RuntimeError(
            f"{sealed} audit record(s) of the second factor's types are sealed "
            "into the audit chains; downgrading would break them"
        )

    for table in TABLES:
        op.drop_table(table)
    op.execute("DROP TYPE mfa_purposes")
    op.drop_column("users", "mfa_last_step")
    op.drop_column("users", "mfa_secret")

    op.execute(
        f"DELETE FROM security_events WHERE event_type::text IN ({new_values_sql})"
    )
    for table, enum, old_values in (
        ("security_events", "security_event_types", SECURITY_OLD_VALUES),
        ("audit_logs", "audit_event_types", AUDIT_OLD_VALUES),
    ):
        old_values_sql = ", ".join(f"'{value}'" for value in old_values)
        op.execute(f"ALTER TYPE {enum} RENAME TO {enum}_old")
        op.execute(f"CREATE TYPE {enum} AS ENUM ({old_values_sql})")
        op.execute(
            f"ALTER TABLE {table} ALTER COLUMN event_type TYPE {enum} "
            f"USING event_type::text::{enum}"
        )
        op.execute(f"DROP TYPE {enum}_old")
