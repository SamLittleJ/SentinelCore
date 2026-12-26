"""The second factor: setting it up, signing in with it, and removing it."""

import threading
from base64 import b32decode
from datetime import timedelta
from urllib.parse import parse_qs, urlsplit

import pytest
from cryptography.exceptions import InvalidTag
from fastapi.testclient import TestClient
from pydantic import ValidationError
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app import cli
from app.api.cookies import SESSION_COOKIE
from app.core import totp
from app.core.config import Settings, settings
from app.core.database import database_now
from app.core.encryption import decrypt, encrypt
from app.models.audit_log import AuditEventType, AuditLog
from app.models.mfa import MfaChallenge, MfaPurpose, MfaRecoveryCode
from app.models.security_event import (
    SecurityEvent,
    SecurityEventType,
    SecuritySeverity,
)
from app.models.user import User, UserRole
from app.models.user_session import UserSession
from app.services.mfa_service import (
    MFA_ROLES,
    _use_code,
    delete_expired_challenges,
    find_challenge,
)
from tests.accounts import PASSWORD, create_account, current_code, turn_on_mfa
from tests.conftest import TestingSessionLocal, rewriting_history, system_session

pytestmark = pytest.mark.enforces_mfa

REASON = "Lost phone, confirmed in person"
PRIVILEGED = sorted(MFA_ROLES)


def email_of(username: str) -> str:
    return f"{username}@example.com"


def start(client: TestClient, username: str, password: str = PASSWORD) -> dict:
    """The first step of a sign-in, for an API client."""
    response = client.post(
        "/auth/login", json={"email": email_of(username), "password": password}
    )
    assert response.status_code == 200, response.text
    return response.json()


def answer(client: TestClient, challenge: dict, code: str):
    return client.post(
        "/auth/mfa",
        json={"challenge_token": challenge["challenge_token"], "code": code},
    )


def sign_in(client: TestClient, username: str, secret: bytes, steps: int = 0):
    challenge = start(client, username)
    assert challenge["status"] == "mfa_required"
    return answer(client, challenge, current_code(secret, steps))


def bearer(response) -> dict[str, str]:
    assert response.status_code == 200, response.text
    return {"Authorization": f"Bearer {response.json()['token']['access_token']}"}


def headers_without_mfa(client: TestClient, username: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {start(client, username)['access_token']}"}


def forget_last_step(user_id: int) -> None:
    """As if the last code was long ago, so the current one works again."""
    with system_session() as db:
        db.execute(update(User).where(User.id == user_id).values(mfa_last_step=None))
        db.commit()


def wrong(secret: bytes) -> str:
    """Six digits that are no code of the steps around now."""
    near = {current_code(secret, steps) for steps in range(-3, 4)}
    return next(code for code in ("000000", "111111", "222222") if code not in near)


def events_of(db: Session, event_type: SecurityEventType) -> list[SecurityEvent]:
    db.expire_all()
    return list(
        db.scalars(select(SecurityEvent).where(SecurityEvent.event_type == event_type))
    )


def sessions_of(db: Session, user_id: int) -> int:
    db.expire_all()
    return len(
        db.scalars(
            select(UserSession).where(
                UserSession.user_id == user_id, UserSession.revoked_at.is_(None)
            )
        ).all()
    )


# The codes themselves


@pytest.mark.parametrize(
    ("timestamp", "code"),
    [
        (59, "94287082"),
        (1111111109, "07081804"),
        (1111111111, "14050471"),
        (1234567890, "89005924"),
        (2000000000, "69279037"),
        (20000000000, "65353130"),
    ],
)
def test_codes_match_the_test_vectors_of_rfc_6238(timestamp: int, code: str) -> None:
    secret = b"12345678901234567890"
    assert totp.code_for(secret, totp.step_at(timestamp), digits=8) == code
    assert totp.code_for(secret, totp.step_at(timestamp)) == code[-6:]


def test_a_code_works_one_step_early_or_late_and_no_further() -> None:
    secret = b"12345678901234567890"
    now = 1_800_000_000
    step = totp.step_at(now)
    accepted = [
        offset
        for offset in range(-4, 5)
        if totp.matching_step(secret, totp.code_for(secret, step + offset), now, None)
        is not None
    ]
    assert accepted == [-1, 0, 1]


def test_a_step_already_used_or_earlier_never_matches() -> None:
    secret = b"12345678901234567890"
    now = 1_800_000_000
    step = totp.step_at(now)
    for offset, last_step, expected in (
        (0, step, None),
        (-1, step, None),
        (1, step, step + 1),
        (0, step - 1, step),
    ):
        code = totp.code_for(secret, step + offset)
        assert totp.matching_step(secret, code, now, last_step) == expected


def test_the_qr_code_holds_what_an_app_needs() -> None:
    uri = urlsplit(totp.provisioning_uri(b"12345678901234567890", "ana+x@example.com"))
    assert (uri.scheme, uri.netloc) == ("otpauth", "totp")
    assert uri.path == "/SentinelCore%3Aana%2Bx%40example.com"
    assert parse_qs(uri.query) == {
        "secret": ["GEZDGNBVGY3TQOJQGEZDGNBVGY3TQOJQ"],
        "issuer": ["SentinelCore"],
        "algorithm": ["SHA1"],
        "digits": ["6"],
        "period": ["30"],
    }


# The stored secret


def test_a_stored_secret_opens_only_for_its_own_account() -> None:
    stored = encrypt(b"the secret", "mfa:user:1")
    assert decrypt(stored, "mfa:user:1") == b"the secret"
    assert encrypt(b"the secret", "mfa:user:1") != stored
    with pytest.raises(InvalidTag):
        decrypt(stored, "mfa:user:2")


def test_the_database_holds_no_secret_in_the_clear(
    client: TestClient, db_session: Session
) -> None:
    create_account("ada", role=UserRole.ADMIN)
    challenge = start(client, "ada")
    secret = challenge["setup"]["secret"]
    codes = answer(client, challenge, code_of(challenge)).json()["recovery_codes"]

    ada = db_session.scalars(select(User)).one()
    assert ada.mfa_secret is not None
    assert secret not in ada.mfa_secret
    hashes = db_session.scalars(select(MfaRecoveryCode.code_hash)).all()
    assert len(set(hashes)) == len(set(codes)) == 10
    assert not {code.replace("-", "") for code in codes} & set(hashes)


@pytest.mark.parametrize("key", ["short", "secret", "chain"])
def test_the_encryption_key_must_be_long_and_its_own(key: str) -> None:
    values = {"secret": "s" * 32, "chain": "c" * 32}
    with pytest.raises(ValidationError, match="MFA_ENCRYPTION_KEY"):
        Settings(
            _env_file=None,  # type: ignore[call-arg]
            database_url="postgresql://localhost/none",
            secret_key=values["secret"],
            audit_chain_key=values["chain"],  # type: ignore[arg-type]
            mfa_encryption_key=values.get(key, key),  # type: ignore[arg-type]
        )


# Setting it up while signing in


def code_of(challenge: dict, steps: int = 0) -> str:
    """The code of the app that `challenge` asks to set up."""
    return current_code(b32decode(challenge["setup"]["secret"]), steps)


@pytest.mark.parametrize("role", PRIVILEGED)
def test_a_privileged_role_gets_no_session_before_it_has_a_second_factor(
    client: TestClient, db_session: Session, role: UserRole
) -> None:
    user_id = create_account("ada", role=role)

    challenge = start(client, "ada")

    assert challenge["status"] == "mfa_enrollment_required"
    assert "access_token" not in challenge
    assert sessions_of(db_session, user_id) == 0
    assert events_of(db_session, SecurityEventType.LOGIN_SUCCESS) == []

    response = answer(client, challenge, code_of(challenge))

    assert len(response.json()["recovery_codes"]) == 10
    me = client.get("/users/me", headers=bearer(response)).json()
    assert me["mfa_enabled"] is True
    assert len(events_of(db_session, SecurityEventType.MFA_ENABLED)) == 1
    assert len(events_of(db_session, SecurityEventType.LOGIN_SUCCESS)) == 1
    assert start(client, "ada")["status"] == "mfa_required"


def test_a_user_signs_in_with_the_password_alone(client: TestClient) -> None:
    create_account("alice")
    assert "access_token" in start(client, "alice")


def test_only_the_first_of_two_set_ups_counts(client: TestClient) -> None:
    create_account("ada", role=UserRole.ADMIN)
    first, second = start(client, "ada"), start(client, "ada")

    assert answer(client, first, code_of(first)).status_code == 200
    assert answer(client, second, code_of(second)).status_code == 404


# Signing in with it


def test_a_browser_gets_its_session_as_a_cookie_only_after_the_code(
    client: TestClient,
) -> None:
    # Secure cookies are kept and sent back over https only.
    client.base_url = "https://testserver"
    secret = turn_on_mfa(create_account("alice"))

    response = client.post(
        "/auth/session", json={"email": email_of("alice"), "password": PASSWORD}
    )

    assert response.status_code == 200
    assert response.json()["status"] == "mfa_required"
    assert response.json()["setup"] is None
    assert SESSION_COOKIE not in client.cookies
    response = answer(client, response.json(), current_code(secret))
    assert response.json() == {"token": None, "recovery_codes": None}
    assert SESSION_COOKIE in client.cookies
    assert client.get("/users/me").status_code == 200


def test_an_api_client_gets_no_cookie(client: TestClient) -> None:
    secret = turn_on_mfa(create_account("alice"))
    bearer(sign_in(client, "alice", secret))
    assert SESSION_COOKIE not in client.cookies


def test_the_oauth2_form_cannot_skip_the_second_factor(
    client: TestClient, db_session: Session
) -> None:
    user_id = create_account("alice")
    turn_on_mfa(user_id)
    response = client.post(
        "/auth/token", data={"username": email_of("alice"), "password": PASSWORD}
    )
    assert response.status_code == 403
    assert sessions_of(db_session, user_id) == 0


def test_a_code_works_once(client: TestClient) -> None:
    secret = turn_on_mfa(create_account("alice"))
    assert sign_in(client, "alice", secret).status_code == 200
    assert sign_in(client, "alice", secret).status_code == 401


def test_a_challenge_works_once(client: TestClient) -> None:
    secret = turn_on_mfa(create_account("alice"))
    challenge = start(client, "alice")
    assert answer(client, challenge, current_code(secret)).status_code == 200
    assert answer(client, challenge, current_code(secret, 1)).status_code == 404


def test_a_challenge_expires_and_is_deleted(
    client: TestClient, db_session: Session
) -> None:
    secret = turn_on_mfa(create_account("alice"))
    challenge = start(client, "alice")
    assert delete_expired_challenges(db_session) == 0
    db_session.execute(
        update(MfaChallenge).values(
            expires_at=database_now(db_session) - timedelta(seconds=1)
        )
    )
    db_session.commit()

    assert answer(client, challenge, current_code(secret)).status_code == 404
    assert delete_expired_challenges(db_session) == 1


@pytest.mark.parametrize(
    "token", ["", "nonsense", "smc_deadbeef_x", "scr_deadbeef_x", "smc__"]
)
def test_an_unknown_challenge_gets_the_answer_of_a_used_one(
    client: TestClient, token: str
) -> None:
    response = client.post(
        "/auth/mfa", json={"challenge_token": token, "code": "123456"}
    )
    assert response.status_code == (404 if token else 422)


def test_a_challenge_needs_its_whole_token(client: TestClient) -> None:
    secret = turn_on_mfa(create_account("alice"))
    challenge = start(client, "alice")
    altered = {"challenge_token": challenge["challenge_token"][:-2] + "zz"}
    assert answer(client, altered, current_code(secret)).status_code == 404


def test_a_challenge_stops_after_its_wrong_codes(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    # The lockout would come first otherwise.
    monkeypatch.setattr(settings, "login_max_failed_attempts", 100)
    secret = turn_on_mfa(create_account("alice"))
    challenge = start(client, "alice")
    for _ in range(settings.mfa_challenge_max_failures):
        assert answer(client, challenge, wrong(secret)).status_code == 401
    assert answer(client, challenge, current_code(secret)).status_code == 404


def test_wrong_codes_lock_the_email_out_across_challenges(
    client: TestClient, db_session: Session
) -> None:
    secret = turn_on_mfa(create_account("alice"))
    waiting = start(client, "alice")
    for attempt in range(settings.login_max_failed_attempts):
        response = answer(client, start(client, "alice"), wrong(secret))
        last = attempt == settings.login_max_failed_attempts - 1
        assert response.status_code == (429 if last else 401)

    # Neither the right code nor the right password helps during the lockout.
    assert answer(client, waiting, current_code(secret)).status_code == 429
    response = client.post(
        "/auth/login", json={"email": email_of("alice"), "password": PASSWORD}
    )
    assert response.status_code == 429
    assert len(events_of(db_session, SecurityEventType.BRUTE_FORCE_DETECTED)) == 1
    failures = events_of(db_session, SecurityEventType.MFA_CODE_FAILED)
    assert len(failures) == settings.login_max_failed_attempts
    assert events_of(db_session, SecurityEventType.LOGIN_FAILED) == []


def test_the_right_password_alone_does_not_reset_the_lockout_count(
    client: TestClient,
) -> None:
    secret = turn_on_mfa(create_account("alice"))
    for _ in range(settings.login_max_failed_attempts - 1):
        answer(client, start(client, "alice"), wrong(secret))
    start(client, "alice")
    assert answer(client, start(client, "alice"), wrong(secret)).status_code == 429


def test_wrong_codes_use_up_the_address_limit(
    client: TestClient, monkeypatch: pytest.MonkeyPatch, db_session: Session
) -> None:
    monkeypatch.setattr(settings, "login_address_burst", 2)
    secret = turn_on_mfa(create_account("alice"))
    challenge = start(client, "alice")
    assert answer(client, challenge, wrong(secret)).status_code == 401
    assert answer(client, challenge, wrong(secret)).status_code == 401
    assert answer(client, challenge, current_code(secret)).status_code == 429
    assert len(events_of(db_session, SecurityEventType.LOGIN_ADDRESS_LIMITED)) == 1


@pytest.mark.parametrize("change", ["deactivate", "lock", "password"])
def test_a_half_finished_sign_in_ends_with_the_accounts_sessions(
    client: TestClient, change: str
) -> None:
    owner = bearer(answer(client, *with_code(client, create_owner_account(), "owner")))
    user_id = create_account("alice")
    secret = turn_on_mfa(user_id)
    challenge = start(client, "alice")
    if change == "deactivate":
        response = client.patch(
            f"/admin/users/{user_id}/status", json={"is_active": False}, headers=owner
        )
    elif change == "lock":
        response = client.post(
            f"/admin/users/{user_id}/lock",
            json={"duration_hours": 1, "reason": REASON},
            headers=owner,
        )
    else:
        token = client.post(
            f"/admin/users/{user_id}/password-reset",
            json={"reason": REASON},
            headers=owner,
        ).json()["token"]
        response = client.post(
            "/auth/password-resets/accept",
            json={"token": token, "password": "a-brand-new-password"},
        )
    assert response.is_success, response.text

    assert answer(client, challenge, current_code(secret)).status_code == 404


def create_owner_account() -> bytes:
    return turn_on_mfa(create_account("owner", role=UserRole.OWNER))


def with_code(client: TestClient, secret: bytes, username: str) -> tuple[dict, str]:
    return start(client, username), current_code(secret)


def test_two_requests_cannot_use_one_code(client: TestClient) -> None:
    """The second waits for the account's row, then sees the step used."""
    user_id = create_account("alice")
    secret = turn_on_mfa(user_id)
    tokens = [start(client, "alice")["challenge_token"] for _ in range(2)]
    code = current_code(secret)
    purposes = frozenset(MfaPurpose)
    results: list[bool] = []

    with system_session() as first:
        found = find_challenge(first, tokens[0], purposes)
        assert found is not None

        def second() -> None:
            with system_session() as db:
                other = find_challenge(db, tokens[1], purposes)
                assert other is not None
                results.append(_use_code(db, other[1], code, None, None))

        thread = threading.Thread(target=second)
        thread.start()
        thread.join(timeout=0.5)
        assert thread.is_alive()  # Waiting for the lock.
        assert _use_code(first, found[1], code, None, None)
        first.commit()
        thread.join(timeout=10)
    assert results == [False]


# Recovery codes


def recovery_codes(client: TestClient) -> tuple[bytes, list[str]]:
    challenge = start(client, "ada")
    response = answer(client, challenge, code_of(challenge))
    secret = b32decode(challenge["setup"]["secret"])
    return secret, response.json()["recovery_codes"]


def test_a_recovery_code_stands_in_for_the_app_once(
    client: TestClient, db_session: Session
) -> None:
    create_account("ada", role=UserRole.ADMIN)
    _, codes = recovery_codes(client)

    response = answer(client, start(client, "ada"), f" {codes[0].upper()} ")

    status = client.get("/users/me/mfa", headers=bearer(response)).json()
    assert status == {"enabled": True, "required": True, "recovery_codes_left": 9}
    (event,) = events_of(db_session, SecurityEventType.RECOVERY_CODE_USED)
    assert event.severity == SecuritySeverity.WARN
    assert answer(client, start(client, "ada"), codes[0]).status_code == 401
    assert answer(client, start(client, "ada"), codes[1]).status_code == 200


def test_a_recovery_code_is_worth_nothing_on_another_account(
    client: TestClient,
) -> None:
    create_account("ada", role=UserRole.ADMIN)
    _, codes = recovery_codes(client)
    turn_on_mfa(create_account("alice"))
    assert answer(client, start(client, "alice"), codes[0]).status_code == 401


def test_new_recovery_codes_replace_the_old_ones(client: TestClient) -> None:
    ada = create_account("ada", role=UserRole.ADMIN)
    secret, old = recovery_codes(client)
    forget_last_step(ada)
    headers = bearer(sign_in(client, "ada", secret))
    forget_last_step(ada)

    response = client.post(
        "/users/me/mfa/recovery-codes",
        json={"current_password": PASSWORD, "code": current_code(secret)},
        headers=headers,
    )

    new = response.json()["recovery_codes"]
    assert len(new) == 10
    assert not set(new) & set(old)
    assert answer(client, start(client, "ada"), old[0]).status_code == 401
    assert answer(client, start(client, "ada"), new[0]).status_code == 200


# In your own account


def test_a_user_turns_it_on_and_off(client: TestClient, db_session: Session) -> None:
    user_id = create_account("alice")
    headers = headers_without_mfa(client, "alice")
    status = client.get("/users/me/mfa", headers=headers).json()
    assert status == {"enabled": False, "required": False, "recovery_codes_left": 0}

    challenge = client.post(
        "/users/me/mfa/enroll", json={"current_password": PASSWORD}, headers=headers
    ).json()
    # Started in the account, so it is no way to sign in.
    assert answer(client, challenge, code_of(challenge)).status_code == 404
    body = {
        "challenge_token": challenge["challenge_token"],
        "code": code_of(challenge),
    }
    response = client.post("/users/me/mfa/confirm", json=body, headers=headers)
    assert len(response.json()["recovery_codes"]) == 10
    assert start(client, "alice")["status"] == "mfa_required"

    forget_last_step(user_id)
    response = client.post(
        "/users/me/mfa/disable",
        json={"current_password": PASSWORD, "code": code_of(challenge)},
        headers=headers,
    )
    assert response.status_code == 204
    assert "access_token" in start(client, "alice")
    assert db_session.scalars(select(MfaRecoveryCode)).all() == []
    audited = db_session.scalars(
        select(AuditLog.event_type).where(AuditLog.event_type.in_(MFA_AUDIT))
    ).all()
    assert audited == [AuditEventType.MFA_ENABLED, AuditEventType.MFA_DISABLED]


MFA_AUDIT = (AuditEventType.MFA_ENABLED, AuditEventType.MFA_DISABLED)


def test_someone_elses_set_up_cannot_be_confirmed(client: TestClient) -> None:
    create_account("alice")
    create_account("bob")
    challenge = client.post(
        "/users/me/mfa/enroll",
        json={"current_password": PASSWORD},
        headers=headers_without_mfa(client, "alice"),
    ).json()
    response = client.post(
        "/users/me/mfa/confirm",
        json={
            "challenge_token": challenge["challenge_token"],
            "code": code_of(challenge),
        },
        headers=headers_without_mfa(client, "bob"),
    )
    assert response.status_code == 404


def test_setting_it_up_asks_for_the_password(
    client: TestClient, db_session: Session
) -> None:
    create_account("alice")
    response = client.post(
        "/users/me/mfa/enroll",
        json={"current_password": "not-the-password"},
        headers=headers_without_mfa(client, "alice"),
    )
    assert response.status_code == 400
    assert len(events_of(db_session, SecurityEventType.LOGIN_FAILED)) == 1
    assert db_session.scalars(select(MfaChallenge)).all() == []


@pytest.mark.parametrize("action", ["disable", "recovery-codes"])
def test_weakening_it_needs_both_factors(client: TestClient, action: str) -> None:
    user_id = create_account("alice")
    secret = turn_on_mfa(user_id)
    headers = bearer(sign_in(client, "alice", secret))
    forget_last_step(user_id)

    answers = [
        client.post(
            f"/users/me/mfa/{action}",
            json={"current_password": password, "code": code},
            headers=headers,
        )
        for password, code in (
            ("not-the-password", current_code(secret)),
            (PASSWORD, wrong(secret)),
        )
    ]

    # The same answer, so neither can be tried on its own.
    assert [response.status_code for response in answers] == [400, 400]
    assert answers[0].json() == answers[1].json()
    status = client.get("/users/me/mfa", headers=headers).json()
    assert (status["enabled"], status["recovery_codes_left"]) == (True, 10)


@pytest.mark.parametrize("role", PRIVILEGED)
def test_a_privileged_role_cannot_turn_it_off(
    client: TestClient, role: UserRole
) -> None:
    user_id = create_account("ada", role=role)
    secret = turn_on_mfa(user_id)
    headers = bearer(sign_in(client, "ada", secret))
    forget_last_step(user_id)
    response = client.post(
        "/users/me/mfa/disable",
        json={"current_password": PASSWORD, "code": current_code(secret)},
        headers=headers,
    )
    assert response.status_code == 403


# Promotion and operator reset


def test_a_promotion_ends_the_sessions_opened_without_it(client: TestClient) -> None:
    secret = create_owner_account()
    owner = bearer(sign_in(client, "owner", secret))
    user_id = create_account("alice")
    alice = headers_without_mfa(client, "alice")

    response = client.patch(
        f"/admin/users/{user_id}/role",
        json={"role": "security_analyst"},
        headers=owner,
    )

    assert response.status_code == 200
    assert client.get("/users/me", headers=alice).status_code == 401
    assert start(client, "alice")["status"] == "mfa_enrollment_required"


@pytest.mark.parametrize(
    ("actor", "target", "expected"),
    [
        (UserRole.OWNER, UserRole.ADMIN, 200),
        (UserRole.OWNER, UserRole.USER, 200),
        (UserRole.ADMIN, UserRole.SECURITY_ANALYST, 200),
        (UserRole.ADMIN, UserRole.ADMIN, 403),
        (UserRole.SECURITY_ANALYST, UserRole.USER, 403),
        (UserRole.USER, UserRole.USER, 403),
    ],
)
def test_who_may_reset_whose_second_factor(
    client: TestClient, actor: UserRole, target: UserRole, expected: int
) -> None:
    secret = turn_on_mfa(create_account("actor", role=actor))
    target_id = create_account("target", role=target)
    turn_on_mfa(target_id)
    response = client.post(
        f"/admin/users/{target_id}/mfa-reset",
        json={"reason": REASON},
        headers=bearer(sign_in(client, "actor", secret)),
    )
    assert response.status_code == expected, response.text


def test_a_reset_signs_out_removes_the_codes_and_alerts(
    client: TestClient, db_session: Session
) -> None:
    admin_id = create_account("ada", role=UserRole.ADMIN)
    admin = bearer(sign_in(client, "ada", turn_on_mfa(admin_id)))
    user_id = create_account("ana", role=UserRole.SECURITY_ANALYST)
    analyst = bearer(sign_in(client, "ana", turn_on_mfa(user_id)))
    body = {"reason": REASON}

    response = client.post(
        f"/admin/users/{user_id}/mfa-reset", json=body, headers=admin
    )

    assert response.json() == {"revoked_sessions": 1}
    assert client.get("/users/me", headers=analyst).status_code == 401
    assert start(client, "ana")["status"] == "mfa_enrollment_required"
    left = select(MfaRecoveryCode).where(MfaRecoveryCode.user_id == user_id)
    assert db_session.scalars(left).all() == []
    (reset,) = events_of(db_session, SecurityEventType.MFA_RESET)
    assert (reset.user_id, reset.target_user_id) == (admin_id, user_id)
    assert REASON in reset.message
    (alert,) = events_of(db_session, SecurityEventType.MFA_RESET_DETECTED)
    assert (alert.severity, alert.mitre_technique) == (
        SecuritySeverity.WARN,
        "T1556.006",
    )
    assert (alert.source, alert.target_user_id) == ("detection", user_id)
    again = client.post(f"/admin/users/{user_id}/mfa-reset", json=body, headers=admin)
    assert again.status_code == 409


def test_another_organizations_account_looks_missing(client: TestClient) -> None:
    secret = turn_on_mfa(create_account("ada", role=UserRole.ADMIN))
    other = create_account("gina", organization="globex")
    turn_on_mfa(other)
    response = client.post(
        f"/admin/users/{other}/mfa-reset",
        json={"reason": REASON},
        headers=bearer(sign_in(client, "ada", secret)),
    )
    assert response.status_code == 404


def test_the_owner_is_reset_from_the_command_line(
    client: TestClient,
    db_session: Session,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.setattr(cli, "SessionLocal", TestingSessionLocal)
    headers = bearer(sign_in(client, "owner", create_owner_account()))

    cli.main(["reset-mfa", "--email", "Owner@example.com"])

    assert "signed out every session" in capsys.readouterr().out
    assert client.get("/users/me", headers=headers).status_code == 401
    assert start(client, "owner")["status"] == "mfa_enrollment_required"
    assert len(events_of(db_session, SecurityEventType.MFA_RESET_DETECTED)) == 1
    with pytest.raises(SystemExit, match="no second factor"):
        cli.main(["reset-mfa", "--email", "owner@example.com"])


# Detection


def fail_codes(client: TestClient, username: str, secret: bytes, count: int) -> None:
    for _ in range(count):
        answer(client, start(client, username), wrong(secret))


def test_wrong_codes_for_one_account_raise_one_alert(
    client: TestClient, db_session: Session, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(settings, "login_max_failed_attempts", 100)
    monkeypatch.setattr(settings, "login_address_burst", 200)
    user_id = create_account("alice")
    secret = turn_on_mfa(user_id)
    threshold = settings.detection_mfa_min_failures

    fail_codes(client, "alice", secret, threshold - 1)
    assert events_of(db_session, SecurityEventType.MFA_CODE_FAILURES_DETECTED) == []
    fail_codes(client, "alice", secret, 1)

    (alert,) = events_of(db_session, SecurityEventType.MFA_CODE_FAILURES_DETECTED)
    assert (alert.severity, alert.mitre_technique) == (
        SecuritySeverity.INCIDENT,
        "T1110.001",
    )
    assert (alert.user_id, alert.source) == (user_id, "detection")
    # Counting starts again after an alert.
    fail_codes(client, "alice", secret, threshold - 1)
    type_ = SecurityEventType.MFA_CODE_FAILURES_DETECTED
    assert len(events_of(db_session, type_)) == 1
    fail_codes(client, "alice", secret, 1)
    assert len(events_of(db_session, type_)) == 2


def test_wrong_codes_of_other_accounts_or_long_ago_do_not_add_up(
    client: TestClient, db_session: Session
) -> None:
    alice = turn_on_mfa(create_account("alice"))
    bob = turn_on_mfa(create_account("bob"))
    fail_codes(client, "alice", alice, 2)
    fail_codes(client, "bob", bob, 2)
    with rewriting_history(db_session) as owner:
        owner.execute(
            update(SecurityEvent)
            .where(SecurityEvent.event_type == SecurityEventType.MFA_CODE_FAILED)
            .values(created_at=SecurityEvent.created_at - timedelta(minutes=16))
        )
    fail_codes(client, "alice", alice, 1)
    assert events_of(db_session, SecurityEventType.MFA_CODE_FAILURES_DETECTED) == []
