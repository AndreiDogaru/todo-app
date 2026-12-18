from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

# The todo routes need a login.
pytestmark = pytest.mark.usefixtures("logged_in")


def test_returns_the_requested_todo(client: TestClient) -> None:
    client.post("/todos", json={"name": "Another todo"})
    todo_id = client.post("/todos", json={"name": "Learn FastAPI"}).json()["id"]

    response = client.get(f"/todos/{todo_id}")

    assert response.status_code == 200
    assert response.json()["id"] == todo_id
    assert response.json()["name"] == "Learn FastAPI"
    assert response.json() in client.get("/todos").json()


def test_returns_404_when_the_todo_does_not_exist(client: TestClient) -> None:
    client.post("/todos", json={"name": "Another todo"})

    response = client.get(f"/todos/{uuid4()}")

    assert response.status_code == 404
    assert response.json() == {"detail": "Todo not found"}


def test_rejects_an_id_that_is_not_a_uuid(client: TestClient) -> None:
    response = client.get("/todos/not-an-id")

    assert response.status_code == 422
