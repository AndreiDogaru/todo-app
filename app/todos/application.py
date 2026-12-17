"""Application layer: the things a user can do, one function per use case."""

from uuid import UUID

from app.todos.domain import TodoItem, TodoRepository


def create_todo(name: str, repository: TodoRepository) -> UUID:
    todo = TodoItem(name=name)
    repository.add(todo)
    return todo.id
