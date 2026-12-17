from datetime import datetime
from uuid import UUID, uuid4

from fastapi.testclient import TestClient

from app.todos.infrastructure import InMemoryTodoRepository


def test_returns_the_requested_todo(
    client: TestClient, repository: InMemoryTodoRepository
) -> None:
    client.post("/todos", json={"name": "Another todo"})
    todo_id = client.post("/todos", json={"name": "Learn FastAPI"}).json()["id"]

    response = client.get(f"/todos/{todo_id}")

    assert response.status_code == 200
    todo = response.json()
    assert todo.keys() == {"id", "name", "done", "created_at"}
    assert todo["id"] == todo_id
    assert todo["name"] == "Learn FastAPI"
    stored = repository.items[UUID(todo_id)]
    assert datetime.fromisoformat(todo["created_at"]) == stored.created_at


def test_returns_404_when_the_todo_does_not_exist(client: TestClient) -> None:
    client.post("/todos", json={"name": "Another todo"})

    response = client.get(f"/todos/{uuid4()}")

    assert response.status_code == 404
    assert response.json() == {"detail": "Todo not found"}


def test_rejects_an_id_that_is_not_a_uuid(client: TestClient) -> None:
    response = client.get("/todos/not-an-id")

    assert response.status_code == 422
