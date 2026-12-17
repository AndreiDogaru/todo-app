"""Application layer: the things a user can do, one method per use case."""

from uuid import UUID

from app.todos.domain import (
    TodoItem,
    TodoNotFoundError,
    TodoRepository,
    move,
    renumber,
)


class TodoService:
    def __init__(self, repository: TodoRepository) -> None:
        self._repository = repository

    def create(self, name: str) -> UUID:
        last_position = len(self._repository.list_all())
        todo = TodoItem(name=name, position=last_position + 1)
        self._repository.add(todo)
        return todo.id

    def list_all(self, done: bool | None = None) -> list[TodoItem]:
        return self._repository.list_all(done=done)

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

    def set_done(self, todo_id: UUID, done: bool) -> TodoItem:
        todo = self.get(todo_id)
        todo.done = done
        self._repository.update(todo)
        return todo

    def move(self, todo_id: UUID, position: int) -> TodoItem:
        todo = self.get(todo_id)
        for changed in move(self._repository.list_all(), todo, position):
            self._repository.update(changed)
        return todo

    def delete(self, todo_id: UUID) -> None:
        todo = self.get(todo_id)
        self._repository.delete(todo)
        for changed in renumber(self._repository.list_all()):
            self._repository.update(changed)
