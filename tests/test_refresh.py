import sqlite3
from datetime import UTC, datetime, timedelta
from pathlib import Path
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from httpx2 import Response

EMAIL = "ana@example.com"
PASSWORD = "correct horse"


@pytest.fixture(autouse=True)
def user_id(client: TestClient) -> str:
    response = client.post("/auth/signup", json={"email": EMAIL, "password": PASSWORD})
    return response.json()["id"]


def log_in(client: TestClient) -> str:
    """Return the refresh token."""
    response = client.post(
        "/auth/login", data={"username": EMAIL, "password": PASSWORD}
    )
    return response.json()["refresh_token"]


def refresh(client: TestClient, token: str) -> Response:
    return client.post("/auth/refresh", json={"refresh_token": token})


def assert_rejected(response: Response) -> None:
    assert response.status_code == 401
    assert response.json() == {"detail": "Invalid or expired token"}
    assert response.headers["WWW-Authenticate"] == "Bearer"


def set_expiry(tmp_path: Path, expires_at: datetime) -> None:
    """Change when every login expires, so the tests don't have to wait."""
    connection = sqlite3.connect(tmp_path / "test.db")
    with connection:
        connection.execute(
            "UPDATE logins SET expires_at = ?",
            (expires_at.strftime("%Y-%m-%d %H:%M:%S.%f"),),
        )
    connection.close()


def test_gives_new_tokens_for_the_same_user(client: TestClient, user_id: str) -> None:
    first = log_in(client)

    response = refresh(client, first)

    assert response.status_code == 200
    tokens = response.json()
    assert tokens.keys() == {"access_token", "refresh_token", "token_type"}
    assert tokens["refresh_token"] != first
    me = client.get(
        "/auth/me", headers={"Authorization": f"Bearer {tokens['access_token']}"}
    )
    assert me.json()["id"] == user_id
    assert refresh(client, tokens["refresh_token"]).status_code == 200


def test_using_a_token_twice_cancels_that_login(client: TestClient) -> None:
    other_login = log_in(client)
    first = log_in(client)
    second = refresh(client, first).json()["refresh_token"]

    assert_rejected(refresh(client, first))

    # Either copy could be the stolen one, so the newest token stops working too.
    assert_rejected(refresh(client, second))
    assert refresh(client, other_login).status_code == 200


def test_each_refresh_starts_a_new_30_days(client: TestClient, tmp_path: Path) -> None:
    token = log_in(client)
    set_expiry(tmp_path, datetime.now(UTC) + timedelta(minutes=1))

    refresh(client, token)

    connection = sqlite3.connect(tmp_path / "test.db")
    [(expires_at,)] = connection.execute("SELECT expires_at FROM logins").fetchall()
    connection.close()
    expires = datetime.fromisoformat(expires_at).replace(tzinfo=UTC)
    in_30_days = datetime.now(UTC) + timedelta(days=30)
    assert in_30_days - timedelta(minutes=1) < expires <= in_30_days


def test_rejects_an_expired_token(client: TestClient, tmp_path: Path) -> None:
    token = log_in(client)
    set_expiry(tmp_path, datetime.now(UTC) - timedelta(seconds=1))

    assert_rejected(refresh(client, token))


@pytest.mark.parametrize(
    "token",
    [
        pytest.param("", id="empty"),
        pytest.param("nonsense", id="no login id"),
        pytest.param("nonsense.secret", id="invalid login id"),
        pytest.param(f"{uuid4()}.secret", id="unknown login"),
    ],
)
def test_rejects_a_made_up_token(client: TestClient, token: str) -> None:
    assert_rejected(refresh(client, token))
