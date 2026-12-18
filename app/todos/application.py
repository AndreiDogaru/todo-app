"""Application layer: the things a user can do, one method per use case."""

from datetime import date
from uuid import UUID

from app.tags.application import TagService
from app.todos.domain import (
    TodoItem,
    TodoNotFoundError,
    TodoRepository,
    TodoTag,
    move,
    renumber,
)


class TodoService:
    def __init__(self, repository: TodoRepository, tags: TagService) -> None:
        self._repository = repository
        # Another module's service: it knows which tags exist and who owns them.
        self._tags = tags

    def create(self, name: str, owner_id: UUID, due_date: date | None) -> UUID:
        last_position = len(self._repository.list_all(owner_id=owner_id))
        todo = TodoItem(
            name=name, position=last_position + 1, owner_id=owner_id, due_date=due_date
        )
        self._repository.add(todo)
        return todo.id

    def list_all(
        self,
        owner_id: UUID,
        done: bool | None = None,
        due_before: date | None = None,
        due_on: date | None = None,
        tag_id: UUID | None = None,
    ) -> list[TodoItem]:
        return self._repository.list_all(
            done=done,
            owner_id=owner_id,
            due_before=due_before,
            due_on=due_on,
            tag_id=tag_id,
        )

    def get(self, todo_id: UUID, owner_id: UUID) -> TodoItem:
        todo = self._repository.get(todo_id)
        if todo is None:
            raise TodoNotFoundError
        if todo.owner_id != owner_id:
            raise TodoNotFoundError
        return todo

    def rename(self, todo_id: UUID, name: str, owner_id: UUID) -> TodoItem:
        todo = self.get(todo_id, owner_id)
        todo.name = name
        self._repository.update(todo)
        return todo

    def set_done(self, todo_id: UUID, done: bool, owner_id: UUID) -> TodoItem:
        todo = self.get(todo_id, owner_id)
        todo.done = done
        self._repository.update(todo)
        return todo

    def set_due_date(
        self, todo_id: UUID, due_date: date | None, owner_id: UUID
    ) -> TodoItem:
        todo = self.get(todo_id, owner_id)
        todo.due_date = due_date
        self._repository.update(todo)
        return todo

    def set_tags(self, todo_id: UUID, tag_ids: list[UUID], owner_id: UUID) -> TodoItem:
        todo = self.get(todo_id, owner_id)
        # dict.fromkeys drops repeated ids. get raises TagNotFoundError for a tag
        # that doesn't exist or isn't yours, which turns into a 404.
        tags = [self._tags.get(tag_id, owner_id) for tag_id in dict.fromkeys(tag_ids)]
        todo.tags = sorted(
            (TodoTag(id=tag.id, name=tag.name) for tag in tags),
            key=lambda tag: tag.name.lower(),
        )
        self._repository.set_tags(todo)
        return todo

    def move(self, todo_id: UUID, position: int, owner_id: UUID) -> TodoItem:
        todo = self.get(todo_id, owner_id)
        for changed in move(
            self._repository.list_all(owner_id=owner_id), todo, position
        ):
            self._repository.update(changed)
        return todo

    def delete(self, todo_id: UUID, owner_id: UUID) -> None:
        todo = self.get(todo_id, owner_id)
        self._repository.delete(todo)
        for changed in renumber(self._repository.list_all(owner_id=owner_id)):
            self._repository.update(changed)
