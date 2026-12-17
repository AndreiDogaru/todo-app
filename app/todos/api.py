"""API layer: translates between HTTP and the application layer."""

from datetime import datetime
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, status
from pydantic import BaseModel, StringConstraints

from app.todos.application import TodoService
from app.todos.domain import TodoRepository
from app.todos.infrastructure import InMemoryTodoRepository

router = APIRouter(prefix="/todos", tags=["todos"])

# Created once, so every request shares the same storage.
_repository = InMemoryTodoRepository()


def get_todo_repository() -> TodoRepository:
    return _repository


type TodoRepositoryDep = Annotated[TodoRepository, Depends(get_todo_repository)]


def get_todo_service(repository: TodoRepositoryDep) -> TodoService:
    return TodoService(repository)


type TodoServiceDep = Annotated[TodoService, Depends(get_todo_service)]


# The rule for a valid name, shared by every request that sets one.
type TodoName = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]


class CreateTodoRequest(BaseModel):
    name: TodoName


class CreateTodoResponse(BaseModel):
    id: UUID


class UpdateTodoRequest(BaseModel):
    name: TodoName


class TodoResponse(BaseModel):
    id: UUID
    name: str
    created_at: datetime


@router.post("", status_code=status.HTTP_201_CREATED)
def create_todo(body: CreateTodoRequest, service: TodoServiceDep) -> CreateTodoResponse:
    todo_id = service.create(body.name)
    return CreateTodoResponse(id=todo_id)


@router.get("")
def list_todos(service: TodoServiceDep) -> list[TodoResponse]:
    todos = service.list_all()
    return [
        TodoResponse(id=todo.id, name=todo.name, created_at=todo.created_at)
        for todo in todos
    ]


@router.get("/{todo_id}")
def get_todo(todo_id: UUID, service: TodoServiceDep) -> TodoResponse:
    todo = service.get(todo_id)
    return TodoResponse(id=todo.id, name=todo.name, created_at=todo.created_at)


@router.patch("/{todo_id}")
def update_todo(
    todo_id: UUID, body: UpdateTodoRequest, service: TodoServiceDep
) -> TodoResponse:
    todo = service.rename(todo_id, body.name)
    return TodoResponse(id=todo.id, name=todo.name, created_at=todo.created_at)


@router.delete("/{todo_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_todo(todo_id: UUID, service: TodoServiceDep) -> None:
    service.delete(todo_id)
