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
def client(alembic_config: Config) -> Iterator[TestClient]:
    command.upgrade(alembic_config, "head")
    # "with" runs the app's startup and shutdown, like a real server would.
    with TestClient(app) as client:
        yield client
