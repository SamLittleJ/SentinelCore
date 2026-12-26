"""Command-line maintenance tasks.

Usage, from the backend directory:

    python -m app.cli grant-api-login
    python -m app.cli cleanup-sessions
    python -m app.cli verify-audit-chain
    python -m app.cli compare-restore --restored-database sentinelcore_restore_check
    python -m app.cli create-owner --email owner@example.com --username owner
    python -m app.cli reset-password --email owner@example.com
    python -m app.cli reset-mfa --email owner@example.com

`grant-api-login` lets the API's database role sign in with the password in
DATABASE_URL; it runs as the owner of the tables (MIGRATIONS_DATABASE_URL),
after the migrations have created the role.

`verify-audit-chain` checks every audit chain, prints one line for each with
its length and head, and exits with 1 if any is broken. It only reads: it
raises no alert, which the periodic check does.

`compare-restore` compares a restored backup, in another database of the same
server, with the live one, both as the owner of the tables
(MIGRATIONS_DATABASE_URL): the copy's chains verify, each chain's last record
is live with the same seal, and the append-only tables hold rows, no more than
live. It prints counts, never contents, and exits with 1 on any problem
(`make backup-check`, docs/06-backups.md).

`create-owner` reads the password from SENTINELCORE_OWNER_PASSWORD, or asks
for it without echoing it, so it stays out of the shell history. With
`--if-missing` an existing owner is not an error: the command says so and
exits with 0, so a deployment can run it every time.

`reset-password` sets a new password for any account and signs it out
everywhere; it is how the owner, whom nobody can make a reset link for,
recovers a forgotten password. The password comes from
SENTINELCORE_NEW_PASSWORD or a prompt, as for `create-owner`.

`reset-mfa` removes an account's second factor and signs it out everywhere,
for an owner who lost both the phone and the recovery codes.
"""

import argparse
import getpass
import os
from typing import cast

import psycopg
from psycopg import sql
from pydantic import TypeAdapter, ValidationError
from sqlalchemy import create_engine, make_url, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import SessionLocal
from app.core.logging import configure_logging
from app.core.row_security import APP_ROLE, restrict_rows
from app.schemas.user import NewPassword, UserCreate
from app.services.audit_chain_service import verify_chains
from app.services.mfa_service import reset_mfa
from app.services.password_service import reset_password_from_cli
from app.services.restore_check import compare_restore
from app.services.session_cleanup import run_session_cleanup
from app.services.tenancy import SYSTEM
from app.services.user_service import (
    OwnerExistsError,
    create_owner,
    get_user_by_email,
)

# The names of environment variables, not passwords.
OWNER_PASSWORD_ENV = "SENTINELCORE_OWNER_PASSWORD"  # nosec B105
NEW_PASSWORD_ENV = "SENTINELCORE_NEW_PASSWORD"  # nosec B105


def _owner_password() -> str:
    return _password_from(OWNER_PASSWORD_ENV, "Owner password: ")


def _password_from(env: str, prompt: str) -> str:
    password = os.environ.get(env)
    if password:
        return password
    password = getpass.getpass(prompt)
    if getpass.getpass("Repeat the password: ") != password:
        raise SystemExit("The passwords differ.")
    return password


def _create_owner(email: str, username: str, if_missing: bool) -> None:
    try:
        owner_in = UserCreate(
            email=email, username=username, password=_owner_password()
        )
    except ValidationError as exc:
        # Only where and what: the error's input could be the password.
        problems = "; ".join(
            f"{'.'.join(map(str, error['loc']))}: {error['msg']}"
            for error in exc.errors()
        )
        raise SystemExit(f"Invalid owner details: {problems}") from None

    with SessionLocal() as db:
        restrict_rows(db, SYSTEM)
        try:
            owner = create_owner(db, owner_in)
        except OwnerExistsError as exc:
            if if_missing:
                print(f"{exc}; nothing to do.")
                return
            raise SystemExit(f"{exc}; invite other accounts from it.") from None
        except IntegrityError:
            raise SystemExit(
                "An account with this email or username already exists."
            ) from None
    print(f"Created the owner {owner.email} (user_id={owner.id}).")


def _reset_password(email: str) -> None:
    try:
        password = TypeAdapter(NewPassword).validate_python(
            _password_from(NEW_PASSWORD_ENV, "New password: ")
        )
    except ValidationError:
        # Not the error itself: its input is the password.
        raise SystemExit("The password must be 12 to 128 characters long.") from None

    with SessionLocal() as db:
        restrict_rows(db, SYSTEM)
        user = get_user_by_email(db, email.lower())
        if user is None:
            raise SystemExit(f"No account has the email {email}.")
        shown = f"{user.email} (user_id={user.id})"
        # Not its count: CodeQL takes the result of a "password" function for one.
        reset_password_from_cli(db, user, password)
    print(f"Reset the password of {shown} and signed out every session.")


def _reset_mfa(email: str) -> None:
    with SessionLocal() as db:
        restrict_rows(db, SYSTEM)
        user = get_user_by_email(db, email.lower())
        if user is None:
            raise SystemExit(f"No account has the email {email}.")
        if not user.mfa_enabled:
            raise SystemExit(f"{user.email} has no second factor.")
        shown = f"{user.email} (user_id={user.id})"
        # Not its count: CodeQL takes the result of an "mfa" function for a secret.
        reset_mfa(db, user, None, "run on the server")
    print(f"Removed the second factor of {shown} and signed out every session.")


def _grant_api_login() -> None:
    if settings.migrations_database_url is None:
        raise SystemExit("Set MIGRATIONS_DATABASE_URL to the owner of the tables.")
    api = make_url(settings.database_url)
    if not api.username or not api.password:
        raise SystemExit("DATABASE_URL must name the API's role and its password.")

    engine = create_engine(settings.migrations_database_url)
    try:
        with engine.connect() as connection:
            bypasses = connection.scalar(
                text(
                    "SELECT rolsuper OR rolbypassrls FROM pg_roles "
                    "WHERE rolname = :name"
                ),
                {"name": api.username},
            )
            if bypasses is None:
                raise SystemExit(
                    f"No database role {api.username}: run the migrations first."
                )
            if bypasses:
                raise SystemExit(
                    f"The role {api.username} bypasses row-level security; "
                    f"DATABASE_URL must name the API's role, {APP_ROLE}."
                )
            # A role's password cannot be a query parameter, so it is quoted
            # as a literal by the driver.
            statement = sql.SQL("ALTER ROLE {} WITH LOGIN PASSWORD {}").format(
                sql.Identifier(api.username), sql.Literal(api.password)
            )
            driver = cast(psycopg.Connection, connection.connection.driver_connection)
            driver.execute(statement)
            connection.commit()
    finally:
        engine.dispose()
    print(f"The role {api.username} may now sign in with the password in DATABASE_URL.")


def _verify_audit_chain() -> None:
    with SessionLocal() as db:
        restrict_rows(db, SYSTEM)
        checks = verify_chains(db)
    for check in checks:
        chain = (
            "platform"
            if check.organization_id is None
            else f"organization {check.organization_id}"
        )
        state = (
            "intact"
            if check.intact
            else f"BROKEN at record {check.broken_at} ({check.problem})"
        )
        print(f"{chain}: {check.records} records, head {check.head}, {state}")
    if not checks:
        print("No audit records yet.")
    if not all(check.intact for check in checks):
        raise SystemExit(1)


def _compare_restore(restored_database: str) -> None:
    if settings.migrations_database_url is None:
        raise SystemExit("Set MIGRATIONS_DATABASE_URL to the owner of the tables.")
    live_url = make_url(settings.migrations_database_url)
    live_engine = create_engine(live_url)
    restored_engine = create_engine(live_url.set(database=restored_database))
    try:
        with Session(live_engine) as live, Session(restored_engine) as restored:
            report = compare_restore(live, restored)
    finally:
        live_engine.dispose()
        restored_engine.dispose()

    for count in report.counts:
        print(f"{count.table}: restored {count.restored}, live {count.live}")
    for chain in report.chains:
        state = "intact" if chain.check.intact else "BROKEN"
        seal = "same seal as live" if chain.in_live else "NOT in live"
        print(
            f"chain {chain.check.label}: {chain.check.records} records, {state}, {seal}"
        )
    if report.problems:
        for problem in report.problems:
            print(f"PROBLEM {problem}")
        raise SystemExit(1)
    print("The restored copy matches the live history.")


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="python -m app.cli")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser(
        "grant-api-login",
        help="Let the API's database role sign in with the password in "
        "DATABASE_URL, as the owner in MIGRATIONS_DATABASE_URL.",
    )
    commands.add_parser(
        "cleanup-sessions",
        help="Delete sessions that expired or were revoked before the retention "
        "period (SESSION_RETENTION_DAYS).",
    )
    commands.add_parser(
        "verify-audit-chain",
        help="Check the seal of every audit record; exits with 1 if a chain is broken.",
    )
    compare_parser = commands.add_parser(
        "compare-restore",
        help="Compare a restored backup with the live database, as the owner in "
        "MIGRATIONS_DATABASE_URL; exits with 1 on any problem.",
    )
    compare_parser.add_argument("--restored-database", required=True)
    create_owner_parser = commands.add_parser(
        "create-owner",
        help="Create the organization's first owner, who invites everyone else. "
        f"The password comes from {OWNER_PASSWORD_ENV} or a prompt.",
    )
    create_owner_parser.add_argument("--email", required=True)
    create_owner_parser.add_argument("--username", required=True)
    create_owner_parser.add_argument(
        "--if-missing",
        action="store_true",
        help="Exit with 0, creating nothing, when an owner already exists.",
    )
    reset_password_parser = commands.add_parser(
        "reset-password",
        help="Set a new password for an account and sign it out everywhere. "
        f"The password comes from {NEW_PASSWORD_ENV} or a prompt.",
    )
    reset_password_parser.add_argument("--email", required=True)

    reset_mfa_parser = commands.add_parser(
        "reset-mfa",
        help="Remove an account's second factor and sign it out everywhere.",
    )
    reset_mfa_parser.add_argument("--email", required=True)

    args = parser.parse_args(argv)
    configure_logging(settings.log_level, settings.log_format)

    if args.command == "grant-api-login":
        _grant_api_login()
    elif args.command == "cleanup-sessions":
        deleted = run_session_cleanup()
        print(f"Deleted {deleted} stale session(s).")
    elif args.command == "verify-audit-chain":
        _verify_audit_chain()
    elif args.command == "compare-restore":
        _compare_restore(args.restored_database)
    elif args.command == "create-owner":
        _create_owner(args.email, args.username, args.if_missing)
    elif args.command == "reset-password":
        _reset_password(args.email)
    elif args.command == "reset-mfa":
        _reset_mfa(args.email)


if __name__ == "__main__":
    main()
