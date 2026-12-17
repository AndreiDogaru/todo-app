"""Infrastructure layer: how todos are actually stored."""

from uuid import UUID

from app.todos.domain import TodoItem


class InMemoryTodoRepository:
    """Keeps todos in a dict, so they are lost when the app restarts."""

    def __init__(self) -> None:
        self.items: dict[UUID, TodoItem] = {}

    def add(self, todo: TodoItem) -> None:
        self.items[todo.id] = todo

    def list_all(self) -> list[TodoItem]:
        # Dicts keep insertion order, so this is already oldest first.
        return list(self.items.values())
