import sqlite3
from pathlib import Path
from uuid import UUID

import pytest
from fastapi.testclient import TestClient

VALID = {"email": "ana@example.com", "password": "correct horse"}


def stored_users(tmp_path: Path) -> list[tuple[str, str]]:
    """Read the table directly, because no route returns users yet."""
    connection = sqlite3.connect(tmp_path / "test.db")
    rows = connection.execute("SELECT email, password_hash FROM users").fetchall()
    connection.close()
    return rows


def test_returns_only_the_generated_id(client: TestClient) -> None:
    response = client.post("/auth/signup", json=VALID)

    assert response.status_code == 201
    assert response.json().keys() == {"id"}
    UUID(response.json()["id"])  # raises if it is not a valid UUID


def test_stores_a_hash_instead_of_the_password(
    client: TestClient, tmp_path: Path
) -> None:
    client.post("/auth/signup", json=VALID)

    [(email, password_hash)] = stored_users(tmp_path)
    assert email == "ana@example.com"
    assert password_hash.startswith("$argon2id$")
    assert "correct horse" not in password_hash


def test_the_same_password_gets_a_different_hash_each_time(
    client: TestClient, tmp_path: Path
) -> None:
    client.post("/auth/signup", json=VALID)
    client.post("/auth/signup", json={**VALID, "email": "ben@example.com"})

    [(_, first_hash), (_, second_hash)] = stored_users(tmp_path)
    assert first_hash != second_hash


@pytest.mark.parametrize("email", ["ana@example.com", "Ana@Example.com"])
def test_rejects_an_email_that_is_already_registered(
    client: TestClient, tmp_path: Path, email: str
) -> None:
    client.post("/auth/signup", json=VALID)

    response = client.post("/auth/signup", json={**VALID, "email": email})

    assert response.status_code == 409
    assert response.json() == {"detail": "Email is already registered"}
    assert len(stored_users(tmp_path)) == 1


@pytest.mark.parametrize(
    "change",
    [
        pytest.param({"email": "not-an-email"}, id="invalid email"),
        pytest.param({"email": None}, id="no email"),
        pytest.param({"password": "1234567"}, id="password too short"),
        pytest.param({"password": "x" * 129}, id="password too long"),
        pytest.param({"password": None}, id="no password"),
    ],
)
def test_rejects_invalid_details(
    client: TestClient, tmp_path: Path, change: dict[str, str | None]
) -> None:
    response = client.post("/auth/signup", json={**VALID, **change})

    assert response.status_code == 422
    assert stored_users(tmp_path) == []
