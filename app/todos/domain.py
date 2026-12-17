"""Domain layer: what a todo is. Knows nothing about FastAPI or storage."""

from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Protocol
from uuid import UUID, uuid4


@dataclass(kw_only=True)
class TodoItem:
    name: str
    done: bool = False
    id: UUID = field(default_factory=uuid4)
    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))


class TodoNotFoundError(Exception):
    """Raised when no todo has the requested id."""


class TodoRepository(Protocol):
    """What the domain needs from storage, without saying how it is done."""

    def add(self, todo: TodoItem) -> None: ...

    def get(self, todo_id: UUID) -> TodoItem | None:
        """Return the todo with this id, or None if there is none."""
        ...

    def update(self, todo: TodoItem) -> None:
        """Save changes to a todo that is already stored."""
        ...

    def delete(self, todo: TodoItem) -> None:
        """Remove a todo that is already stored."""
        ...

    def list_all(self, done: bool | None = None) -> list[TodoItem]:
        """Return todos, oldest first. None means both done and not done."""
        ...
