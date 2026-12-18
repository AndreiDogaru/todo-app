from datetime import UTC, datetime
from uuid import UUID

import pytest
from fastapi.testclient import TestClient

# The todo routes need a login.
pytestmark = pytest.mark.usefixtures("logged_in")


def test_returns_only_the_generated_id(client: TestClient) -> None:
    response = client.post("/todos", json={"name": "Learn FastAPI"})

    assert response.status_code == 201
    assert response.json().keys() == {"id"}
    UUID(response.json()["id"])  # raises if it is not a valid UUID


def test_stores_the_todo(client: TestClient) -> None:
    before = datetime.now(UTC)
    response = client.post("/todos", json={"name": "Learn FastAPI"})
    after = datetime.now(UTC)

    assert response.status_code == 201
    [todo] = client.get("/todos").json()
    assert todo["id"] == response.json()["id"]
    assert todo["name"] == "Learn FastAPI"
    assert before <= datetime.fromisoformat(todo["created_at"]) <= after


def test_each_todo_gets_its_own_id(client: TestClient) -> None:
    first = client.post("/todos", json={"name": "Same name"})
    second = client.post("/todos", json={"name": "Same name"})

    assert first.status_code == second.status_code == 201
    assert first.json()["id"] != second.json()["id"]
    assert len(client.get("/todos").json()) == 2


@pytest.mark.parametrize("body", [{}, {"name": ""}, {"name": "   "}])
def test_rejects_a_missing_or_blank_name(
    client: TestClient, body: dict[str, str]
) -> None:
    response = client.post("/todos", json=body)

    assert response.status_code == 422
    assert client.get("/todos").json() == []
