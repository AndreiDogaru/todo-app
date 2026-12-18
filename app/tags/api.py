"""API layer: translates between HTTP and the application layer."""

from typing import Annotated, Self
from uuid import UUID

from fastapi import APIRouter, Depends, status
from pydantic import BaseModel, StringConstraints

from app.auth.api import CurrentUserDep
from app.database import SessionDep
from app.tags.application import TagService
from app.tags.domain import TagItem, TagRepository
from app.tags.infrastructure import SqlTagRepository

router = APIRouter(prefix="/tags", tags=["tags"])


def get_tag_repository(session: SessionDep) -> TagRepository:
    return SqlTagRepository(session)


type TagRepositoryDep = Annotated[TagRepository, Depends(get_tag_repository)]


def get_tag_service(repository: TagRepositoryDep) -> TagService:
    return TagService(repository)


type TagServiceDep = Annotated[TagService, Depends(get_tag_service)]

# The rule for a valid name, shared by every request that sets one.
type TagName = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=50)
]


class CreateTagRequest(BaseModel):
    name: TagName


class CreateTagResponse(BaseModel):
    id: UUID


class UpdateTagRequest(BaseModel):
    name: TagName


class TagResponse(BaseModel):
    id: UUID
    name: str

    @classmethod
    def from_tag(cls, tag: TagItem) -> Self:
        return cls(
            id=tag.id,
            name=tag.name,
        )


@router.post("", status_code=status.HTTP_201_CREATED)
def create_tag(
    body: CreateTagRequest, service: TagServiceDep, user: CurrentUserDep
) -> CreateTagResponse:
    tag_id = service.create(body.name, user.id)
    return CreateTagResponse(id=tag_id)


@router.get("")
def list_tags(
    service: TagServiceDep,
    user: CurrentUserDep,
) -> list[TagResponse]:
    tags = service.list_all(owner_id=user.id)
    return [TagResponse.from_tag(tag) for tag in tags]


@router.put("/{tag_id}")
def update_tag(
    tag_id: UUID,
    body: UpdateTagRequest,
    service: TagServiceDep,
    user: CurrentUserDep,
) -> TagResponse:
    tag = service.rename(tag_id, body.name, user.id)
    return TagResponse.from_tag(tag)


@router.delete("/{tag_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_tag(tag_id: UUID, service: TagServiceDep, user: CurrentUserDep) -> None:
    service.delete(tag_id, user.id)
