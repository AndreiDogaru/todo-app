"""Domain layer: what a todo is. Knows nothing about FastAPI or storage."""

from dataclasses import dataclass, field
from datetime import UTC, date, datetime
from typing import Protocol
from uuid import UUID, uuid4


@dataclass(kw_only=True)
class TodoTag:
    """A tag as a todo sees it: just enough to show it."""

    id: UUID
    name: str


@dataclass(kw_only=True)
class TodoItem:
    name: str
    position: int
    done: bool = False
    due_date: date | None = None
    id: UUID = field(default_factory=uuid4)
    owner_id: UUID
    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))
    # In alphabetical order, ignoring case. default_factory gives each todo its own list.
    tags: list[TodoTag] = field(default_factory=list[TodoTag])


class TodoNotFoundError(Exception):
    """Raised when no todo has the requested id."""


class InvalidPositionError(Exception):
    """Raised when a todo can't be moved to the requested position."""

    def __init__(self, last_position: int) -> None:
        super().__init__(f"Position must be between 1 and {last_position}")


def renumber(todos: list[TodoItem]) -> list[TodoItem]:
    """Give the todos positions 1, 2, 3... in list order. Return the changed ones."""
    changed: list[TodoItem] = []
    for position, todo in enumerate(todos, start=1):
        if todo.position != position:
            todo.position = position
            changed.append(todo)
    return changed


def move(todos: list[TodoItem], todo: TodoItem, position: int) -> list[TodoItem]:
    """Move a todo and shift the ones in between. Return every todo that changed."""
    if not 1 <= position <= len(todos):
        raise InvalidPositionError(last_position=len(todos))
    todos.remove(todo)
    todos.insert(position - 1, todo)
    return renumber(todos)


class TodoRepository(Protocol):
    """What the domain needs from storage, without saying how it is done."""

    def add(self, todo: TodoItem) -> None: ...

    def get(self, todo_id: UUID) -> TodoItem | None:
        """Return the todo with this id, or None if there is none."""
        ...

    def update(self, todo: TodoItem) -> None:
        """Save changes to a todo that is already stored, apart from its tags."""
        ...

    def set_tags(self, todo: TodoItem) -> None:
        """Save which tags a stored todo has, replacing the ones it had."""
        ...

    def delete(self, todo: TodoItem) -> None:
        """Remove a todo that is already stored."""
        ...

    def list_all(
        self,
        owner_id: UUID,
        done: bool | None = None,
        due_before: date | None = None,
        due_on: date | None = None,
        tag_id: UUID | None = None,
    ) -> list[TodoItem]:
        """Return todos by position. Filter by done status, due dates and a tag."""
        ...
