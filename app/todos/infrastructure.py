"""Infrastructure layer: how todos are actually stored."""

from uuid import UUID

from app.todos.domain import TodoItem


class InMemoryTodoRepository:
    """Keeps todos in a dict, so they are lost when the app restarts."""

    def __init__(self) -> None:
        self.items: dict[UUID, TodoItem] = {}

    def add(self, todo: TodoItem) -> None:
        self.items[todo.id] = todo

    def get(self, todo_id: UUID) -> TodoItem | None:
        return self.items.get(todo_id)

    def update(self, todo: TodoItem) -> None:
        # Replacing the value of an existing key keeps its place in the dict.
        self.items[todo.id] = todo

    def delete(self, todo: TodoItem) -> None:
        del self.items[todo.id]

    def list_all(self, done: bool | None = None) -> list[TodoItem]:
        # Dicts keep insertion order, so this is already oldest first.
        return [
            todo for todo in self.items.values() if done is None or todo.done == done
        ]
