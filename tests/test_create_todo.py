from collections.abc import Iterator
from datetime import UTC, datetime
from uuid import UUID

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.todos.api import get_todo_repository
from app.todos.infrastructure import InMemoryTodoRepository


@pytest.fixture
def repository() -> InMemoryTodoRepository:
    return InMemoryTodoRepository()


@pytest.fixture
def client(repository: InMemoryTodoRepository) -> Iterator[TestClient]:
    # Give every test its own empty storage instead of the app's shared one.
    app.dependency_overrides[get_todo_repository] = lambda: repository
    yield TestClient(app)
    app.dependency_overrides.clear()


def test_returns_only_the_generated_id(client: TestClient) -> None:
    response = client.post("/todos", json={"name": "Learn FastAPI"})

    assert response.status_code == 201
    assert response.json().keys() == {"id"}
    UUID(response.json()["id"])  # raises if it is not a valid UUID


def test_stores_the_todo(
    client: TestClient, repository: InMemoryTodoRepository
) -> None:
    before = datetime.now(UTC)
    response = client.post("/todos", json={"name": "Learn FastAPI"})
    after = datetime.now(UTC)

    assert response.status_code == 201
    todo_id = UUID(response.json()["id"])
    todo = repository.items[todo_id]
    assert todo.id == todo_id
    assert todo.name == "Learn FastAPI"
    assert before <= todo.created_at <= after


def test_each_todo_gets_its_own_id(
    client: TestClient, repository: InMemoryTodoRepository
) -> None:
    first = client.post("/todos", json={"name": "Same name"})
    second = client.post("/todos", json={"name": "Same name"})

    assert first.status_code == second.status_code == 201
    assert first.json()["id"] != second.json()["id"]
    assert len(repository.items) == 2


@pytest.mark.parametrize("body", [{}, {"name": ""}, {"name": "   "}])
def test_rejects_a_missing_or_blank_name(
    client: TestClient, repository: InMemoryTodoRepository, body: dict[str, str]
) -> None:
    response = client.post("/todos", json=body)

    assert response.status_code == 422
    assert not repository.items
