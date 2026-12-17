from collections.abc import Iterator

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
