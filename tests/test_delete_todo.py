from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

# The todo routes need a login.
pytestmark = pytest.mark.usefixtures("logged_in")


def test_deletes_only_the_requested_todo(client: TestClient) -> None:
    todo_id = client.post("/todos", json={"name": "Delete me"}).json()["id"]
    client.post("/todos", json={"name": "Keep me"})
    [_, kept] = client.get("/todos").json()

    response = client.delete(f"/todos/{todo_id}")

    assert response.status_code == 204
    assert response.content == b""
    # The other todo only moves up, into the free position.
    assert client.get("/todos").json() == [{**kept, "position": 1}]


def test_returns_404_when_the_todo_does_not_exist(client: TestClient) -> None:
    client.post("/todos", json={"name": "Existing"})
    before = client.get("/todos").json()

    response = client.delete(f"/todos/{uuid4()}")

    assert response.status_code == 404
    assert response.json() == {"detail": "Todo not found"}
    assert client.get("/todos").json() == before


def test_returns_404_when_the_todo_was_already_deleted(client: TestClient) -> None:
    todo_id = client.post("/todos", json={"name": "Delete me"}).json()["id"]
    client.delete(f"/todos/{todo_id}")

    response = client.delete(f"/todos/{todo_id}")

    assert response.status_code == 404
