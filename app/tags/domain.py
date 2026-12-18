"""Domain layer: what a tag is. Knows nothing about FastAPI or storage."""

from dataclasses import dataclass, field
from typing import Protocol
from uuid import UUID, uuid4


@dataclass(kw_only=True)
class TagItem:
    name: str
    id: UUID = field(default_factory=uuid4)
    owner_id: UUID


class TagNotFoundError(Exception):
    """Raised when no tag has the requested id."""


class TagAlreadyExistsError(Exception):
    """Raised when a tag with the given name already exists."""


class TagRepository(Protocol):
    """What the domain needs from storage, without saying how it is done."""

    def add(self, tag: TagItem) -> None: ...

    def get(self, tag_id: UUID) -> TagItem | None:
        """Return the tag with this id, or None if there is none."""
        ...

    def get_by_name(self, name: str, owner_id: UUID) -> TagItem | None:
        """Return the tag with this name, or None if there is none."""
        ...

    def update(self, tag: TagItem) -> None:
        """Save changes to a tag that is already stored."""
        ...

    def delete(self, tag: TagItem) -> None:
        """Remove a tag that is already stored."""
        ...

    def list_all(
        self,
        owner_id: UUID,
    ) -> list[TagItem]:
        """Return the owner's tags, in alphabetical order ignoring case."""
        ...
