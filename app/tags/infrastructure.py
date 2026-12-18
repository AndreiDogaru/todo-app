"""Infrastructure layer: how tags are actually stored."""

from uuid import UUID

from sqlalchemy import func
from sqlmodel import Field, Session, SQLModel, select

from app.tags.domain import TagItem


class TagRow(SQLModel, table=True):
    """The tag table. Separate from TagItem, so the domain stays free of SQL."""

    __tablename__ = "tag"  # pyright: ignore[reportAssignmentType]

    # Text, because SQLModel would store a UUID without its dashes in SQLite.
    id: str = Field(primary_key=True)
    # Indexed, because every list of tags is for one owner.
    owner_id: str = Field(foreign_key="users.id", index=True)
    name: str

    def to_tag(self) -> TagItem:
        return TagItem(
            id=UUID(self.id),
            owner_id=UUID(self.owner_id),
            name=self.name,
        )


class SqlTagRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def add(self, tag: TagItem) -> None:
        self._session.add(
            TagRow(
                id=str(tag.id),
                owner_id=str(tag.owner_id),
                name=tag.name,
            )
        )

    def get(self, tag_id: UUID) -> TagItem | None:
        row = self._session.get(TagRow, str(tag_id))
        return row.to_tag() if row else None

    def get_by_name(self, name: str, owner_id: UUID) -> TagItem | None:
        query = select(TagRow).where(
            func.lower(TagRow.name) == name.lower(), TagRow.owner_id == str(owner_id)
        )
        row = self._session.exec(query).first()
        return row.to_tag() if row else None

    def update(self, tag: TagItem) -> None:
        row = self._session.get_one(TagRow, str(tag.id))
        row.name = tag.name

    def delete(self, tag: TagItem) -> None:
        self._session.delete(self._session.get_one(TagRow, str(tag.id)))

    def list_all(
        self,
        owner_id: UUID,
    ) -> list[TagItem]:
        query = (
            select(TagRow)
            .order_by(func.lower(TagRow.name))
            .where(TagRow.owner_id == str(owner_id))
        )
        return [row.to_tag() for row in self._session.exec(query)]
