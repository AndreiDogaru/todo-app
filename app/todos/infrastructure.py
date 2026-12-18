"""Infrastructure layer: how todos are actually stored."""

from datetime import UTC, date, datetime
from uuid import UUID

from sqlmodel import Field, Session, SQLModel, col, select

from app.todos.domain import TodoItem


class TodoRow(SQLModel, table=True):
    """The todo table. Separate from TodoItem, so the domain stays free of SQL."""

    __tablename__ = "todo"  # pyright: ignore[reportAssignmentType]

    # Text, because SQLModel would store a UUID without its dashes in SQLite.
    id: str = Field(primary_key=True)
    # Indexed, because every list of todos is for one owner.
    owner_id: str = Field(foreign_key="users.id", index=True)
    name: str
    position: int
    done: bool
    due_date: date | None = None
    created_at: datetime

    def to_todo(self) -> TodoItem:
        return TodoItem(
            id=UUID(self.id),
            owner_id=UUID(self.owner_id),
            name=self.name,
            position=self.position,
            done=self.done,
            due_date=self.due_date,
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
                owner_id=str(todo.owner_id),
                name=todo.name,
                position=todo.position,
                done=todo.done,
                due_date=todo.due_date,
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
        row.due_date = todo.due_date

    def delete(self, todo: TodoItem) -> None:
        self._session.delete(self._session.get_one(TodoRow, str(todo.id)))

    def list_all(
        self,
        owner_id: UUID,
        done: bool | None = None,
        due_before: date | None = None,
        due_on: date | None = None,
    ) -> list[TodoItem]:
        query = (
            select(TodoRow)
            .order_by(col(TodoRow.position))
            .where(TodoRow.owner_id == str(owner_id))
        )
        if done is not None:
            query = query.where(TodoRow.done == done)
        if due_before is not None:
            query = query.where(col(TodoRow.due_date) < due_before)
        if due_on is not None:
            query = query.where(TodoRow.due_date == due_on)
        return [row.to_todo() for row in self._session.exec(query)]
