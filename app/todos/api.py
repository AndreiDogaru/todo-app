"""API layer: translates between HTTP and the application layer."""

from datetime import datetime
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, status
from pydantic import BaseModel, StringConstraints

from app.todos import application
from app.todos.domain import TodoRepository
from app.todos.infrastructure import InMemoryTodoRepository

router = APIRouter(prefix="/todos", tags=["todos"])

# Created once, so every request shares the same storage.
_repository = InMemoryTodoRepository()


def get_todo_repository() -> TodoRepository:
    return _repository


TodoRepositoryDep = Annotated[TodoRepository, Depends(get_todo_repository)]


class CreateTodoRequest(BaseModel):
    name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]


class CreateTodoResponse(BaseModel):
    id: UUID


class TodoResponse(BaseModel):
    id: UUID
    name: str
    created_at: datetime


@router.post("", status_code=status.HTTP_201_CREATED)
def create_todo(
    body: CreateTodoRequest, repository: TodoRepositoryDep
) -> CreateTodoResponse:
    todo_id = application.create_todo(name=body.name, repository=repository)
    return CreateTodoResponse(id=todo_id)


@router.get("")
def list_todos(repository: TodoRepositoryDep) -> list[TodoResponse]:
    todos = application.list_todos(repository=repository)
    return [
        TodoResponse(id=todo.id, name=todo.name, created_at=todo.created_at)
        for todo in todos
    ]
