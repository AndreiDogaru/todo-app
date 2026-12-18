from collections.abc import Iterator
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient

from app import database
from app.main import app


@pytest.fixture
def alembic_config(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Config:
    """Alembic, pointed at an empty database that only this test uses."""
    monkeypatch.setattr(database, "DATABASE_URL", f"sqlite:///{tmp_path / 'test.db'}")
    return Config(toml_file="pyproject.toml")


@pytest.fixture
def secret_key(monkeypatch: pytest.MonkeyPatch) -> str:
    """The key that signs tokens, so the tests don't need a .env file."""
    key = "a-secret-key-that-only-the-tests-use"
    monkeypatch.setenv("SECRET_KEY", key)
    return key


@pytest.fixture
def client(alembic_config: Config, secret_key: str) -> Iterator[TestClient]:
    command.upgrade(alembic_config, "head")
    # "with" runs the app's startup and shutdown, like a real server would.
    with TestClient(app) as client:
        yield client


def log_in(client: TestClient, email: str) -> dict[str, str]:
    """Sign up and log in, and return the header that proves who you are."""
    password = "correct horse"
    client.post("/auth/signup", json={"email": email, "password": password})
    response = client.post(
        "/auth/login", data={"username": email, "password": password}
    )
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


@pytest.fixture
def logged_in(client: TestClient) -> None:
    """Sign up and log in, so that every request from client sends a token."""
    client.headers.update(log_in(client, "tester@example.com"))


@pytest.fixture
def other_user(client: TestClient) -> dict[str, str]:
    """A second person. Pass this as headers= to send a request as them."""
    return log_in(client, "someone-else@example.com")
