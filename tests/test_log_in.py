import sqlite3
from datetime import UTC, datetime, timedelta
from pathlib import Path
from uuid import uuid4

import jwt
import pytest
from fastapi.testclient import TestClient
from httpx2 import Response

EMAIL = "ana@example.com"
PASSWORD = "correct horse"


@pytest.fixture
def user_id(client: TestClient) -> str:
    response = client.post("/auth/signup", json={"email": EMAIL, "password": PASSWORD})
    return response.json()["id"]


def log_in(client: TestClient, email: str, password: str) -> Response:
    # OAuth2 logs in with form data, and calls the field "username".
    return client.post("/auth/login", data={"username": email, "password": password})


def get_me(client: TestClient, token: str) -> Response:
    return client.get("/auth/me", headers={"Authorization": f"Bearer {token}"})


def stored_logins(tmp_path: Path) -> list[tuple[str, str, str, str]]:
    """Read the table directly, because no route returns logins."""
    connection = sqlite3.connect(tmp_path / "test.db")
    rows = connection.execute(
        "SELECT id, user_id, secret_hash, expires_at FROM logins"
    ).fetchall()
    connection.close()
    return rows


def in_minutes(minutes: int) -> datetime:
    return datetime.now(UTC) + timedelta(minutes=minutes)


@pytest.mark.parametrize("email", ["ana@example.com", "Ana@Example.com"])
def test_logging_in_gives_a_token_for_that_user(
    client: TestClient, user_id: str, email: str
) -> None:
    client.post("/auth/signup", json={"email": "ben@example.com", "password": PASSWORD})

    response = log_in(client, email, PASSWORD)

    assert response.status_code == 200
    assert response.json().keys() == {"access_token", "refresh_token", "token_type"}
    assert response.json()["token_type"] == "bearer"
    me = get_me(client, response.json()["access_token"])
    assert me.status_code == 200
    assert me.json() == {"id": user_id, "email": EMAIL}


def test_access_tokens_expire_after_30_minutes(
    client: TestClient, user_id: str, secret_key: str
) -> None:
    token = log_in(client, EMAIL, PASSWORD).json()["access_token"]

    claims = jwt.decode(token, secret_key, algorithms=["HS256"])

    assert claims.keys() == {"sub", "exp"}
    expires = datetime.fromtimestamp(claims["exp"], UTC)
    assert in_minutes(29) < expires <= in_minutes(30)


def test_logging_in_saves_a_login_for_30_days(
    client: TestClient, user_id: str, tmp_path: Path
) -> None:
    log_in(client, EMAIL, PASSWORD)

    [(_, login_user_id, _, expires_at)] = stored_logins(tmp_path)
    assert login_user_id == user_id
    expires = datetime.fromisoformat(expires_at).replace(tzinfo=UTC)
    thirty_days = 30 * 24 * 60
    assert in_minutes(thirty_days - 1) < expires <= in_minutes(thirty_days)


@pytest.mark.usefixtures("user_id")
def test_stores_a_hash_instead_of_the_refresh_token(
    client: TestClient, tmp_path: Path
) -> None:
    token = log_in(client, EMAIL, PASSWORD).json()["refresh_token"]

    [(login_id, _, secret_hash, _)] = stored_logins(tmp_path)
    token_login_id, secret = token.split(".")
    assert token_login_id == login_id
    assert len(secret) >= 43  # 32 random bytes, written as text
    assert secret != secret_hash


@pytest.mark.usefixtures("user_id")
def test_each_login_is_separate(client: TestClient, tmp_path: Path) -> None:
    first = log_in(client, EMAIL, PASSWORD).json()["refresh_token"]
    second = log_in(client, EMAIL, PASSWORD).json()["refresh_token"]

    assert first != second
    assert len(stored_logins(tmp_path)) == 2


@pytest.mark.parametrize(
    ("email", "password"),
    [
        pytest.param(EMAIL, "wrong password", id="wrong password"),
        pytest.param("nobody@example.com", PASSWORD, id="unknown email"),
    ],
)
@pytest.mark.usefixtures("user_id")
def test_rejects_wrong_details_without_saying_which(
    client: TestClient, tmp_path: Path, email: str, password: str
) -> None:
    response = log_in(client, email, password)

    assert response.status_code == 401
    assert response.json() == {"detail": "Incorrect email or password"}
    assert stored_logins(tmp_path) == []


def test_requires_a_token(client: TestClient) -> None:
    response = client.get("/auth/me")

    assert response.status_code == 401
    assert response.headers["WWW-Authenticate"] == "Bearer"


def test_rejects_tokens_it_should_not_trust(
    client: TestClient, user_id: str, secret_key: str
) -> None:
    valid = {"sub": user_id, "exp": in_minutes(5)}
    other_key = "a-different-key-that-the-app-doesnt-know"
    # Proves the tokens below fail for the reason given, not a mistake in the test.
    assert get_me(client, jwt.encode(valid, secret_key)).status_code == 200

    tokens = {
        "nonsense": "nonsense",
        "expired": jwt.encode({**valid, "exp": in_minutes(-1)}, secret_key),
        "never expires": jwt.encode({"sub": user_id}, secret_key),
        "signed with another key": jwt.encode(valid, other_key),
        "not signed": jwt.encode(valid, "", algorithm="none"),
        "not a user id": jwt.encode({**valid, "sub": "ana"}, secret_key),
        "user doesn't exist": jwt.encode({**valid, "sub": str(uuid4())}, secret_key),
    }
    for reason, token in tokens.items():
        response = get_me(client, token)
        assert response.status_code == 401, reason
        assert response.json() == {"detail": "Invalid or expired token"}, reason
        assert response.headers["WWW-Authenticate"] == "Bearer", reason


def test_the_docs_log_in_through_the_right_address(client: TestClient) -> None:
    schemes = client.get("/openapi.json").json()["components"]["securitySchemes"]

    [scheme] = schemes.values()
    assert scheme["flows"]["password"]["tokenUrl"] == "auth/login"
