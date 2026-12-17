"""Application layer: the things a user can do, one method per use case."""

from uuid import UUID

from app.todos.domain import TodoItem, TodoNotFoundError, TodoRepository


class TodoService:
    def __init__(self, repository: TodoRepository) -> None:
        self._repository = repository

    def create(self, name: str) -> UUID:
        todo = TodoItem(name=name)
        self._repository.add(todo)
        return todo.id

    def list_all(self) -> list[TodoItem]:
        return self._repository.list_all()

    def get(self, todo_id: UUID) -> TodoItem:
        todo = self._repository.get(todo_id)
        if todo is None:
            raise TodoNotFoundError
        return todo

    def rename(self, todo_id: UUID, name: str) -> TodoItem:
        todo = self.get(todo_id)
        todo.name = name
        self._repository.update(todo)
        return todo

    def delete(self, todo_id: UUID) -> None:
        todo = self.get(todo_id)
        self._repository.delete(todo)
