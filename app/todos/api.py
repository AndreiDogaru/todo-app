"""API layer: translates between HTTP and the application layer."""

from datetime import date, datetime
from typing import Annotated, Self
from uuid import UUID

from fastapi import APIRouter, Depends, status
from pydantic import BaseModel, StringConstraints

from app.auth.api import CurrentUserDep
from app.database import SessionDep
from app.todos.application import TodoService
from app.todos.domain import TodoItem, TodoRepository
from app.todos.infrastructure import SqlTodoRepository

router = APIRouter(prefix="/todos", tags=["todos"])


def get_todo_repository(session: SessionDep) -> TodoRepository:
    return SqlTodoRepository(session)


type TodoRepositoryDep = Annotated[TodoRepository, Depends(get_todo_repository)]


def get_todo_service(repository: TodoRepositoryDep) -> TodoService:
    return TodoService(repository)


type TodoServiceDep = Annotated[TodoService, Depends(get_todo_service)]


# The rule for a valid name, shared by every request that sets one.
type TodoName = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]


class CreateTodoRequest(BaseModel):
    name: TodoName
    due_date: date | None = None


class CreateTodoResponse(BaseModel):
    id: UUID


class UpdateTodoRequest(BaseModel):
    name: TodoName


class SetTodoDoneRequest(BaseModel):
    done: bool


class MoveTodoRequest(BaseModel):
    position: int


class SetTodoDueDateRequest(BaseModel):
    due_date: date | None


class TodoResponse(BaseModel):
    id: UUID
    name: str
    done: bool
    position: int
    due_date: date | None
    created_at: datetime

    @classmethod
    def from_todo(cls, todo: TodoItem) -> Self:
        return cls(
            id=todo.id,
            name=todo.name,
            done=todo.done,
            position=todo.position,
            due_date=todo.due_date,
            created_at=todo.created_at,
        )


@router.post("", status_code=status.HTTP_201_CREATED)
def create_todo(
    body: CreateTodoRequest, service: TodoServiceDep, user: CurrentUserDep
) -> CreateTodoResponse:
    todo_id = service.create(body.name, user.id, body.due_date)
    return CreateTodoResponse(id=todo_id)


@router.get("")
def list_todos(
    service: TodoServiceDep,
    user: CurrentUserDep,
    done: bool | None = None,
    due_before: date | None = None,
    due_on: date | None = None,
) -> list[TodoResponse]:
    todos = service.list_all(
        done=done, owner_id=user.id, due_before=due_before, due_on=due_on
    )
    return [TodoResponse.from_todo(todo) for todo in todos]


@router.get("/{todo_id}")
def get_todo(
    todo_id: UUID, service: TodoServiceDep, user: CurrentUserDep
) -> TodoResponse:
    todo = service.get(todo_id, user.id)
    return TodoResponse.from_todo(todo)


@router.put("/{todo_id}")
def update_todo(
    todo_id: UUID,
    body: UpdateTodoRequest,
    service: TodoServiceDep,
    user: CurrentUserDep,
) -> TodoResponse:
    todo = service.rename(todo_id, body.name, user.id)
    return TodoResponse.from_todo(todo)


@router.put("/{todo_id}/done")
def set_todo_done(
    todo_id: UUID,
    body: SetTodoDoneRequest,
    service: TodoServiceDep,
    user: CurrentUserDep,
) -> TodoResponse:
    todo = service.set_done(todo_id, body.done, user.id)
    return TodoResponse.from_todo(todo)


@router.put("/{todo_id}/position")
def move_todo(
    todo_id: UUID, body: MoveTodoRequest, service: TodoServiceDep, user: CurrentUserDep
) -> TodoResponse:
    todo = service.move(todo_id, body.position, user.id)
    return TodoResponse.from_todo(todo)


@router.put("/{todo_id}/due-date")
def set_todo_due_date(
    todo_id: UUID,
    body: SetTodoDueDateRequest,
    service: TodoServiceDep,
    user: CurrentUserDep,
) -> TodoResponse:
    todo = service.set_due_date(todo_id, body.due_date, user.id)
    return TodoResponse.from_todo(todo)


@router.delete("/{todo_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_todo(todo_id: UUID, service: TodoServiceDep, user: CurrentUserDep) -> None:
    service.delete(todo_id, user.id)
