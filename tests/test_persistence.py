import sqlite3
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.main import app

# The todo routes need a login.
pytestmark = pytest.mark.usefixtures("logged_in")


def test_todos_survive_a_restart(client: TestClient) -> None:
    todo_id = client.post("/todos", json={"name": "Learn SQLModel"}).json()["id"]
    client.put(f"/todos/{todo_id}/done", json={"done": True})
    before = client.get("/todos").json()

    # A second client starts the app again, on the same database file.
    with TestClient(app, headers=dict(client.headers)) as restarted:
        assert restarted.get("/todos").json() == before


def test_ids_look_the_same_in_the_database_and_the_api(
    client: TestClient, tmp_path: Path
) -> None:
    todo_id = client.post("/todos", json={"name": "Learn SQLModel"}).json()["id"]

    connection = sqlite3.connect(tmp_path / "test.db")
    stored = connection.execute("SELECT id FROM todo").fetchall()
    connection.close()

    assert stored == [(todo_id,)]
