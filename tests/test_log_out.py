import sqlite3
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from httpx2 import Response

EMAIL = "ana@example.com"
PASSWORD = "correct horse"


@pytest.fixture(autouse=True)
def user(client: TestClient) -> None:
    client.post("/auth/signup", json={"email": EMAIL, "password": PASSWORD})


def log_in(client: TestClient) -> str:
    """Return the refresh token."""
    response = client.post(
        "/auth/login", data={"username": EMAIL, "password": PASSWORD}
    )
    return response.json()["refresh_token"]


def refresh(client: TestClient, token: str) -> Response:
    return client.post("/auth/refresh", json={"refresh_token": token})


def log_out(client: TestClient, token: str) -> Response:
    return client.post("/auth/logout", json={"refresh_token": token})


def test_cancels_only_that_login(client: TestClient) -> None:
    other_login = log_in(client)
    token = log_in(client)

    response = log_out(client, token)

    assert response.status_code == 204
    assert response.content == b""
    assert refresh(client, token).status_code == 401
    assert refresh(client, other_login).status_code == 200


def test_logging_out_twice_is_fine(client: TestClient) -> None:
    token = log_in(client)
    log_out(client, token)

    assert log_out(client, token).status_code == 204


def test_an_already_used_token_still_logs_out(client: TestClient) -> None:
    first = log_in(client)
    second = refresh(client, first).json()["refresh_token"]

    assert log_out(client, first).status_code == 204

    assert refresh(client, second).status_code == 401


def test_rejects_something_that_is_not_a_refresh_token(client: TestClient) -> None:
    response = log_out(client, "nonsense")

    assert response.status_code == 401
    assert response.json() == {"detail": "Invalid or expired token"}


def test_logging_in_deletes_expired_logins(client: TestClient, tmp_path: Path) -> None:
    expired = log_in(client)
    active = log_in(client)
    connection = sqlite3.connect(tmp_path / "test.db")
    with connection:
        connection.execute(
            "UPDATE logins SET expires_at = '2020-01-01 00:00:00.000000' WHERE id = ?",
            (expired.split(".")[0],),
        )

    new = log_in(client)

    ids = {id for (id,) in connection.execute("SELECT id FROM logins")}
    connection.close()
    assert ids == {active.split(".")[0], new.split(".")[0]}
