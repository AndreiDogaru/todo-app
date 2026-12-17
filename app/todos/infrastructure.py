"""Infrastructure layer: how todos are actually stored."""

from datetime import UTC, datetime
from uuid import UUID

from sqlmodel import Field, Session, SQLModel, col, select

from app.todos.domain import TodoItem


class TodoRow(SQLModel, table=True):
    """The todo table. Separate from TodoItem, so the domain stays free of SQL."""

    __tablename__ = "todo"  # pyright: ignore[reportAssignmentType]

    # Text, because SQLModel would store a UUID without its dashes in SQLite.
    id: str = Field(primary_key=True)
    name: str
    position: int
    done: bool
    created_at: datetime

    def to_todo(self) -> TodoItem:
        return TodoItem(
            id=UUID(self.id),
            name=self.name,
            position=self.position,
            done=self.done,
            # SQLite doesn't store time zones. We always save UTC, so add it back.
            created_at=self.created_at.replace(tzinfo=UTC),
        )


class SqlTodoRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def add(self, todo: TodoItem) -> None:
        self._session.add(
            TodoRow(
                id=str(todo.id),
                name=todo.name,
                position=todo.position,
                done=todo.done,
                created_at=todo.created_at,
            )
        )

    def get(self, todo_id: UUID) -> TodoItem | None:
        row = self._session.get(TodoRow, str(todo_id))
        return row.to_todo() if row else None

    def update(self, todo: TodoItem) -> None:
        row = self._session.get_one(TodoRow, str(todo.id))
        row.name = todo.name
        row.position = todo.position
        row.done = todo.done

    def delete(self, todo: TodoItem) -> None:
        self._session.delete(self._session.get_one(TodoRow, str(todo.id)))

    def list_all(self, done: bool | None = None) -> list[TodoItem]:
        query = select(TodoRow).order_by(col(TodoRow.position))
        if done is not None:
            query = query.where(TodoRow.done == done)
        return [row.to_todo() for row in self._session.exec(query)]
