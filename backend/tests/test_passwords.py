from datetime import timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import cli
from app.core.config import settings
from app.models.audit_log import AuditEventType, AuditLog
from app.models.password_reset import PasswordReset
from app.models.security_event import (
    SecurityEvent,
    SecurityEventType,
    SecuritySeverity,
)
from app.models.user import User, UserRole
from app.models.user_session import UserSession
from tests.accounts import PASSWORD, create_account
from tests.conftest import TestingSessionLocal

NEW_PASSWORD = "a-brand-new-password"  # nosec B105
REASON = "Forgot the password, confirmed by phone"


def log_in(client: TestClient, username: str, password: str = PASSWORD):
    return client.post(
        "/auth/login",
        json={"email": f"{username}@example.com", "password": password},
    )


def headers_for(
    client: TestClient, username: str, password: str = PASSWORD
) -> dict[str, str]:
    response = log_in(client, username, password)
    assert response.status_code == 200, response.text
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


def change(client: TestClient, headers: dict[str, str], current: str, new: str):
    return client.post(
        "/users/me/password",
        json={"current_password": current, "new_password": new},
        headers=headers,
    )


def events_of(db: Session, event_type: SecurityEventType) -> list[SecurityEvent]:
    return list(
        db.scalars(select(SecurityEvent).where(SecurityEvent.event_type == event_type))
    )


def active_sessions(db: Session, user_id: int) -> int:
    db.expire_all()
    return len(
        db.scalars(
            select(UserSession).where(
                UserSession.user_id == user_id, UserSession.revoked_at.is_(None)
            )
        ).all()
    )


# Changing your own password


def test_a_password_change_signs_out_the_other_sessions_only(
    client: TestClient, db_session: Session
) -> None:
    user_id = create_account("alice")
    current = headers_for(client, "alice")
    other = headers_for(client, "alice")

    response = change(client, current, PASSWORD, NEW_PASSWORD)

    assert response.status_code == 200, response.text
    assert response.json() == {"revoked_sessions": 1}
    assert client.get("/users/me", headers=current).status_code == 200
    assert client.get("/users/me", headers=other).status_code == 401
    assert active_sessions(db_session, user_id) == 1
    assert log_in(client, "alice").status_code == 401
    assert log_in(client, "alice", NEW_PASSWORD).status_code == 200

    (event,) = events_of(db_session, SecurityEventType.PASSWORD_CHANGED)
    assert (event.user_id, event.target_user_id) == (user_id, user_id)
    assert event.severity == SecuritySeverity.INFO
    assert db_session.scalar(
        select(AuditLog).where(AuditLog.event_type == AuditEventType.PASSWORD_CHANGED)
    )


def test_the_change_is_in_the_account_activity(
    client: TestClient, db_session: Session
) -> None:
    create_account("alice")
    headers = headers_for(client, "alice")
    assert change(client, headers, PASSWORD, NEW_PASSWORD).status_code == 200

    activity = client.get("/users/me/activity", headers=headers).json()["items"]
    assert activity[0]["event_type"] == "password_changed"
    assert activity[0]["as_target"] is False


def test_a_wrong_current_password_counts_as_a_failed_sign_in(
    client: TestClient, db_session: Session
) -> None:
    create_account("alice")
    headers = headers_for(client, "alice")

    response = change(client, headers, "not-the-password", NEW_PASSWORD)

    assert response.status_code == 400
    assert response.json()["detail"] == "The current password is not correct"
    (failure,) = events_of(db_session, SecurityEventType.LOGIN_FAILED)
    assert failure.email == "alice@example.com"
    assert failure.source == "backend"
    assert not events_of(db_session, SecurityEventType.PASSWORD_CHANGED)
    assert log_in(client, "alice").status_code == 200


def test_wrong_current_passwords_lock_the_email_out(
    client: TestClient, db_session: Session
) -> None:
    create_account("alice")
    headers = headers_for(client, "alice")

    for _ in range(settings.login_max_failed_attempts - 1):
        assert change(client, headers, "wrong-guess-1", NEW_PASSWORD).status_code == 400
    locked = change(client, headers, "wrong-guess-2", NEW_PASSWORD)

    assert locked.status_code == 429
    assert events_of(db_session, SecurityEventType.BRUTE_FORCE_DETECTED)
    # While locked out, not even the right password is checked.
    assert change(client, headers, PASSWORD, NEW_PASSWORD).status_code == 429
    assert log_in(client, "alice").status_code == 429


def test_the_new_password_must_differ_and_follow_the_policy(
    client: TestClient, db_session: Session
) -> None:
    create_account("alice")
    headers = headers_for(client, "alice")

    assert change(client, headers, PASSWORD, PASSWORD).status_code == 400
    assert change(client, headers, PASSWORD, "short").status_code == 422
    assert not events_of(db_session, SecurityEventType.LOGIN_FAILED)


def test_changing_a_password_needs_a_session(client: TestClient) -> None:
    create_account("alice")
    response = client.post(
        "/users/me/password",
        json={"current_password": PASSWORD, "new_password": NEW_PASSWORD},
    )
    assert response.status_code == 401


# Reset links made by an operator


def make_reset(client: TestClient, headers: dict[str, str], user_id: int, **body):
    return client.post(
        f"/admin/users/{user_id}/password-reset",
        json=body or {"reason": REASON},
        headers=headers,
    )


def reset_token(client: TestClient, headers: dict[str, str], user_id: int) -> str:
    response = make_reset(client, headers, user_id)
    assert response.status_code == 201, response.text
    return response.json()["token"]


def preview(client: TestClient, token: str):
    return client.post("/auth/password-resets/preview", json={"token": token})


def accept(client: TestClient, token: str, password: str = NEW_PASSWORD):
    return client.post(
        "/auth/password-resets/accept", json={"token": token, "password": password}
    )


def tampered(token: str) -> str:
    return token[:-1] + ("A" if token[-1] != "A" else "B")


@pytest.fixture()
def admin(client: TestClient) -> dict[str, str]:
    create_account("ada", role=UserRole.ADMIN)
    return headers_for(client, "ada")


def test_a_reset_link_lets_the_person_choose_a_new_password(
    client: TestClient, db_session: Session, admin: dict[str, str]
) -> None:
    alice = create_account("alice")
    alice_session = headers_for(client, "alice")

    response = make_reset(client, admin, alice)
    assert response.status_code == 201, response.text
    created = response.json()
    assert set(created) == {"prefix", "expires_at", "token"}
    token = created["token"]
    assert token.startswith(f"scr_{created['prefix']}_")

    shown = preview(client, token)
    assert shown.status_code == 200
    assert shown.json()["email"] == "alice@example.com"
    assert set(shown.json()) == {"email", "expires_at"}

    assert accept(client, token).status_code == 204
    assert client.get("/users/me", headers=alice_session).status_code == 401
    assert log_in(client, "alice").status_code == 401
    assert log_in(client, "alice", NEW_PASSWORD).status_code == 200
    # Used once, then never again.
    assert accept(client, token, "another-new-password").status_code == 404
    assert preview(client, token).status_code == 404


def test_the_link_stores_only_a_hash_and_records_who_made_it(
    client: TestClient, db_session: Session, admin: dict[str, str]
) -> None:
    alice = create_account("alice")
    token = reset_token(client, admin, alice)

    reset = db_session.scalar(select(PasswordReset))
    assert reset is not None
    assert token.split("_")[2] not in reset.secret_hash
    assert reset.expires_at - reset.created_at == pytest.approx(
        timedelta(hours=settings.password_reset_expire_hours), abs=timedelta(seconds=5)
    )

    (created,) = events_of(db_session, SecurityEventType.PASSWORD_RESET_CREATED)
    assert created.target_user_id == alice
    assert created.severity == SecuritySeverity.WARN
    assert REASON in created.message
    assert token not in created.message

    assert accept(client, token).status_code == 204
    (used,) = events_of(db_session, SecurityEventType.PASSWORD_RESET)
    assert (used.user_id, used.target_user_id) == (alice, alice)


def test_the_person_sees_the_link_in_their_activity_as_someone_elses_action(
    client: TestClient, admin: dict[str, str]
) -> None:
    alice = create_account("alice")
    alice_session = headers_for(client, "alice")
    reset_token(client, admin, alice)

    activity = client.get("/users/me/activity", headers=alice_session).json()["items"]
    assert activity[0]["event_type"] == "password_reset_created"
    assert activity[0]["as_target"] is True


def test_a_new_link_revokes_the_open_one(
    client: TestClient, admin: dict[str, str]
) -> None:
    alice = create_account("alice")
    first = reset_token(client, admin, alice)
    second = reset_token(client, admin, alice)

    assert preview(client, first).status_code == 404
    assert accept(client, second).status_code == 204


@pytest.mark.parametrize(
    ("actor", "target", "status"),
    [
        (UserRole.ADMIN, UserRole.ADMIN, 403),
        (UserRole.SECURITY_ANALYST, UserRole.USER, 403),
        (UserRole.USER, UserRole.USER, 403),
        (UserRole.OWNER, UserRole.ADMIN, 201),
        (UserRole.ADMIN, UserRole.SECURITY_ANALYST, 201),
    ],
)
def test_who_may_make_a_link(
    client: TestClient, actor: UserRole, target: UserRole, status: int
) -> None:
    create_account("actor", role=actor)
    target_id = create_account("target", role=target)
    headers = headers_for(client, "actor")
    assert make_reset(client, headers, target_id).status_code == status


def test_nobody_makes_a_link_for_themselves_or_the_owner(
    client: TestClient, admin: dict[str, str]
) -> None:
    owner_id = create_account("owner", role=UserRole.OWNER)
    owner = headers_for(client, "owner")
    ada = client.get("/users/me", headers=admin).json()["id"]

    assert make_reset(client, admin, ada).status_code == 403
    assert make_reset(client, admin, owner_id).status_code == 404
    assert make_reset(client, owner, owner_id).status_code == 403


def test_another_organizations_account_is_not_found(
    client: TestClient, admin: dict[str, str]
) -> None:
    stranger = create_account("gina", organization="globex")
    assert make_reset(client, admin, stranger).status_code == 404


def test_a_reason_is_required(client: TestClient, admin: dict[str, str]) -> None:
    alice = create_account("alice")
    assert make_reset(client, admin, alice, reason="").status_code == 422
    assert make_reset(client, admin, alice, other="x").status_code == 422


def expire(db: Session) -> None:
    reset = db.scalar(select(PasswordReset))
    assert reset is not None
    reset.expires_at = reset.created_at - timedelta(seconds=1)
    db.commit()


def demote_author(db: Session) -> None:
    author = db.scalar(select(User).where(User.username == "ada"))
    assert author is not None
    author.role = UserRole.USER
    db.commit()


def deactivate_author(db: Session) -> None:
    author = db.scalar(select(User).where(User.username == "ada"))
    assert author is not None
    author.is_active = False
    db.commit()


def deactivate_target(db: Session) -> None:
    target = db.scalar(select(User).where(User.username == "alice"))
    assert target is not None
    target.is_active = False
    db.commit()


@pytest.mark.parametrize(
    "spoil", [expire, demote_author, deactivate_author, deactivate_target]
)
def test_a_link_stops_working_when_it_no_longer_should(
    client: TestClient, db_session: Session, admin: dict[str, str], spoil
) -> None:
    alice = create_account("alice")
    token = reset_token(client, admin, alice)
    spoil(db_session)

    assert preview(client, token).status_code == 404
    assert accept(client, token).status_code == 404
    db_session.expire_all()
    assert not events_of(db_session, SecurityEventType.PASSWORD_RESET)


@pytest.mark.parametrize(
    "spoil", [tampered, lambda token: "scr_unknown_secret", lambda token: "nonsense"]
)
def test_a_wrong_token_gets_the_same_answer(
    client: TestClient, admin: dict[str, str], spoil
) -> None:
    alice = create_account("alice")
    token = reset_token(client, admin, alice)
    for response in (preview(client, spoil(token)), accept(client, spoil(token))):
        assert response.status_code == 404
        assert response.json()["detail"] == (
            "This password reset link is not valid. Ask for a new one."
        )


def test_the_new_password_follows_the_policy(
    client: TestClient, admin: dict[str, str]
) -> None:
    alice = create_account("alice")
    token = reset_token(client, admin, alice)
    assert accept(client, token, "short").status_code == 422
    assert accept(client, token).status_code == 204


# The owner, from the command line


def test_the_cli_resets_any_password_and_signs_out(
    client: TestClient,
    db_session: Session,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    owner_id = create_account("owner", role=UserRole.OWNER)
    owner = headers_for(client, "owner")
    monkeypatch.setattr(cli, "SessionLocal", TestingSessionLocal)
    monkeypatch.setenv(cli.NEW_PASSWORD_ENV, NEW_PASSWORD)

    cli.main(["reset-password", "--email", "Owner@Example.com"])

    assert "signed out every session" in capsys.readouterr().out
    assert client.get("/users/me", headers=owner).status_code == 401
    assert log_in(client, "owner", NEW_PASSWORD).status_code == 200
    (event,) = events_of(db_session, SecurityEventType.PASSWORD_RESET)
    assert event.user_id == owner_id
    assert "command line" in event.message


@pytest.mark.parametrize(
    ("email", "password", "error"),
    [
        ("nobody@example.com", NEW_PASSWORD, "No account has the email"),
        ("owner@example.com", "short", "12 to 128 characters"),
    ],
)
def test_the_cli_refuses_an_unknown_email_or_a_weak_password(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
    email: str,
    password: str,
    error: str,
) -> None:
    create_account("owner", role=UserRole.OWNER)
    monkeypatch.setattr(cli, "SessionLocal", TestingSessionLocal)
    monkeypatch.setenv(cli.NEW_PASSWORD_ENV, password)

    with pytest.raises(SystemExit, match=error) as exited:
        cli.main(["reset-password", "--email", email])
    assert password not in str(exited.value) or password == NEW_PASSWORD
    assert log_in(client, "owner").status_code == 200
