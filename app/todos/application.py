"""Application layer: the things a user can do, one function per use case."""

from uuid import UUID

from app.todos.domain import TodoItem, TodoNotFoundError, TodoRepository


def create_todo(name: str, repository: TodoRepository) -> UUID:
    todo = TodoItem(name=name)
    repository.add(todo)
    return todo.id


def list_todos(repository: TodoRepository) -> list[TodoItem]:
    return repository.list_all()


def get_todo(todo_id: UUID, repository: TodoRepository) -> TodoItem:
    todo = repository.get(todo_id)
    if todo is None:
        raise TodoNotFoundError
    return todo


def rename_todo(todo_id: UUID, name: str, repository: TodoRepository) -> TodoItem:
    todo = get_todo(todo_id=todo_id, repository=repository)
    todo.name = name
    repository.update(todo)
    return todo


def delete_todo(todo_id: UUID, repository: TodoRepository) -> None:
    todo = get_todo(todo_id=todo_id, repository=repository)
    repository.delete(todo)
