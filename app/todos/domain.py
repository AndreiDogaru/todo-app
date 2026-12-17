"""Domain layer: what a todo is. Knows nothing about FastAPI or storage."""

from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Protocol
from uuid import UUID, uuid4


@dataclass(kw_only=True)
class TodoItem:
    name: str
    id: UUID = field(default_factory=uuid4)
    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))


class TodoRepository(Protocol):
    """What the domain needs from storage, without saying how it is done."""

    def add(self, todo: TodoItem) -> None: ...

    def list_all(self) -> list[TodoItem]:
        """Return every todo, oldest first."""
        ...
