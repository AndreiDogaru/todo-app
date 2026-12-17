"""API layer: translates between HTTP and the application layer."""

from datetime import datetime
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, StringConstraints

from app.todos import application
from app.todos.domain import TodoNotFoundError, TodoRepository
from app.todos.infrastructure import InMemoryTodoRepository

router = APIRouter(prefix="/todos", tags=["todos"])

# Created once, so every request shares the same storage.
_repository = InMemoryTodoRepository()


def get_todo_repository() -> TodoRepository:
    return _repository


type TodoRepositoryDep = Annotated[TodoRepository, Depends(get_todo_repository)]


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


@router.get("/{todo_id}")
def get_todo(todo_id: UUID, repository: TodoRepositoryDep) -> TodoResponse:
    try:
        todo = application.get_todo(todo_id=todo_id, repository=repository)
    except TodoNotFoundError as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Todo not found"
        ) from error
    return TodoResponse(id=todo.id, name=todo.name, created_at=todo.created_at)


@router.patch("/{todo_id}")
def update_todo(
    todo_id: UUID, body: UpdateTodoRequest, repository: TodoRepositoryDep
) -> TodoResponse:
    try:
        todo = application.rename_todo(
            todo_id=todo_id, name=body.name, repository=repository
        )
    except TodoNotFoundError as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Todo not found"
        ) from error
    return TodoResponse(id=todo.id, name=todo.name, created_at=todo.created_at)
