"""Application layer: the things a user can do, one method per use case."""

from uuid import UUID

from app.tags.domain import (
    TagAlreadyExistsError,
    TagItem,
    TagNotFoundError,
    TagRepository,
)


class TagService:
    def __init__(self, repository: TagRepository) -> None:
        self._repository = repository

    def create(self, name: str, owner_id: UUID) -> UUID:
        if self._repository.get_by_name(name, owner_id):
            raise TagAlreadyExistsError
        tag = TagItem(name=name, owner_id=owner_id)
        self._repository.add(tag)
        return tag.id

    def get(self, tag_id: UUID, owner_id: UUID) -> TagItem:
        tag = self._repository.get(tag_id)
        if tag is None:
            raise TagNotFoundError
        if tag.owner_id != owner_id:
            raise TagNotFoundError
        return tag

    def rename(self, tag_id: UUID, name: str, owner_id: UUID) -> TagItem:
        tag = self.get(tag_id, owner_id)
        existing = self._repository.get_by_name(name, owner_id)
        if existing and existing.id != tag.id:
            raise TagAlreadyExistsError
        tag.name = name
        self._repository.update(tag)
        return tag

    def delete(self, tag_id: UUID, owner_id: UUID) -> None:
        tag = self.get(tag_id, owner_id)
        self._repository.delete(tag)

    def list_all(self, owner_id: UUID) -> list[TagItem]:
        return self._repository.list_all(owner_id=owner_id)
