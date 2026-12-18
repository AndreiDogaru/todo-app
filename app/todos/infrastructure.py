"""Infrastructure layer: how todos are actually stored."""

from collections.abc import Sequence
from datetime import UTC, date, datetime
from uuid import UUID

from sqlalchemy import func
from sqlmodel import Field, Session, SQLModel, col, select

from app.tags.infrastructure import TagRow
from app.todos.domain import TodoItem, TodoTag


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

    def to_todo(self, tags: list[TodoTag]) -> TodoItem:
        return TodoItem(
            id=UUID(self.id),
            owner_id=UUID(self.owner_id),
            name=self.name,
            position=self.position,
            done=self.done,
            due_date=self.due_date,
            # SQLite doesn't store time zones. We always save UTC, so add it back.
            created_at=self.created_at.replace(tzinfo=UTC),
            tags=tags,
        )


class TodoTagRow(SQLModel, table=True):
    """Which tags each todo has: one row per todo and tag."""

    __tablename__ = "todo_tag"  # pyright: ignore[reportAssignmentType]

    # CASCADE: deleting a todo or a tag deletes its rows here too.
    todo_id: str = Field(foreign_key="todo.id", primary_key=True, ondelete="CASCADE")
    # Indexed, so the database can find a tag's todos without reading every row.
    tag_id: str = Field(
        foreign_key="tag.id", primary_key=True, ondelete="CASCADE", index=True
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
        return self._with_tags([row])[0] if row else None

    def update(self, todo: TodoItem) -> None:
        row = self._session.get_one(TodoRow, str(todo.id))
        row.name = todo.name
        row.position = todo.position
        row.done = todo.done
        row.due_date = todo.due_date

    def set_tags(self, todo: TodoItem) -> None:
        old = select(TodoTagRow).where(TodoTagRow.todo_id == str(todo.id))
        for row in self._session.exec(old):
            self._session.delete(row)
        # Send the deletes first, so a tag the todo keeps isn't added while it still exists.
        self._session.flush()
        for tag in todo.tags:
            self._session.add(TodoTagRow(todo_id=str(todo.id), tag_id=str(tag.id)))

    def delete(self, todo: TodoItem) -> None:
        self._session.delete(self._session.get_one(TodoRow, str(todo.id)))

    def list_all(
        self,
        owner_id: UUID,
        done: bool | None = None,
        due_before: date | None = None,
        due_on: date | None = None,
        tag_id: UUID | None = None,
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
        if tag_id is not None:
            # The todos whose id is among the ones linked to this tag.
            tagged = select(TodoTagRow.todo_id).where(TodoTagRow.tag_id == str(tag_id))
            query = query.where(col(TodoRow.id).in_(tagged))
        return self._with_tags(self._session.exec(query).all())

    def _with_tags(self, rows: Sequence[TodoRow]) -> list[TodoItem]:
        """Turn rows into todos, loading every row's tags in one query."""
        query = (
            select(TodoTagRow.todo_id, TagRow.id, TagRow.name)
            .join(TagRow, col(TagRow.id) == TodoTagRow.tag_id)
            .where(col(TodoTagRow.todo_id).in_([row.id for row in rows]))
            .order_by(func.lower(TagRow.name))
        )
        tags: dict[str, list[TodoTag]] = {row.id: [] for row in rows}
        for todo_id, tag_id, name in self._session.exec(query):
            tags[todo_id].append(TodoTag(id=UUID(tag_id), name=name))
        return [row.to_todo(tags[row.id]) for row in rows]
