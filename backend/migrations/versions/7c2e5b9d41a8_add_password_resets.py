"""add password resets

Revision ID: 7c2e5b9d41a8
Revises: 59ed13bc1e83
Create Date: 2026-12-11 20:00:00.000000

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "7c2e5b9d41a8"
down_revision: str | Sequence[str] | None = "59ed13bc1e83"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

# As in 5d1a3c7e9b20: the API's role, and the rows a transaction may see.
APP_ROLE = "sentinelcore_app"
EVERYTHING = "current_setting('sentinelcore.everything', true) = 'on'"
ORGANIZATION = (
    "nullif(current_setting('sentinelcore.organization_id', true), '')::integer"
)
POLICY = "organization_boundary"
TABLE = "password_resets"

# SQLAlchemy stores enum member names, so the database values are uppercase.
NEW_VALUES = ("PASSWORD_CHANGED", "PASSWORD_RESET_CREATED", "PASSWORD_RESET")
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
)


def upgrade() -> None:
    """Upgrade schema."""
    for enum in ("security_event_types", "audit_event_types"):
        for value in NEW_VALUES:
            op.execute(f"ALTER TYPE {enum} ADD VALUE IF NOT EXISTS '{value}'")

    op.create_table(
        TABLE,
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("prefix", sa.String(length=16), nullable=False),
        sa.Column("secret_hash", sa.String(length=64), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("organization_id", sa.Integer(), nullable=False),
        sa.Column("created_by_id", sa.Integer(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("used_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["created_by_id"], ["users.id"]),
        sa.ForeignKeyConstraint(["organization_id"], ["organizations.id"]),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("prefix"),
    )
    op.create_index(op.f("ix_password_resets_id"), TABLE, ["id"], unique=False)
    op.create_index(
        op.f("ix_password_resets_organization_id"),
        TABLE,
        ["organization_id"],
        unique=False,
    )
    # One open link per account: a new one revokes the old one.
    op.create_index(
        "ix_password_resets_open_user",
        TABLE,
        ["user_id"],
        unique=True,
        postgresql_where=sa.text("used_at IS NULL AND revoked_at IS NULL"),
    )

    # Like invitations: operators create links and the public page uses them;
    # nothing is deleted.
    op.execute(f"GRANT SELECT, INSERT, UPDATE ON {TABLE} TO {APP_ROLE}")
    op.execute(f"GRANT USAGE ON SEQUENCE {TABLE}_id_seq TO {APP_ROLE}")
    op.execute(f"ALTER TABLE {TABLE} ENABLE ROW LEVEL SECURITY")
    op.execute(
        f"CREATE POLICY {POLICY} ON {TABLE} "
        f"USING ({EVERYTHING} OR organization_id = {ORGANIZATION})"
    )


def downgrade() -> None:
    """Downgrade schema.

    Dropping the table drops its policy and privileges. PostgreSQL cannot drop
    enum values, so each type is recreated without the new ones. Security
    events of the new types are deleted, as in earlier downgrades; audit
    records cannot be, since each is sealed into its organization's chain
    (40600bbb2d90), so the downgrade stops if any exists.
    """
    new_values_sql = ", ".join(f"'{value}'" for value in NEW_VALUES)
    sealed = op.get_bind().scalar(
        sa.text(
            "SELECT count(*) FROM audit_logs "
            f"WHERE event_type::text IN ({new_values_sql})"
        )
    )
    if sealed:
        raise RuntimeError(
            f"{sealed} audit record(s) of the password types are sealed into "
            "the audit chains; downgrading would break them"
        )

    op.drop_index("ix_password_resets_open_user", table_name=TABLE)
    op.drop_index(op.f("ix_password_resets_organization_id"), table_name=TABLE)
    op.drop_index(op.f("ix_password_resets_id"), table_name=TABLE)
    op.drop_table(TABLE)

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
