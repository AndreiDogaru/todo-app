"""Domain layer: what a user is. Knows nothing about FastAPI or storage."""

from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Protocol
from uuid import UUID, uuid4


@dataclass(kw_only=True)
class User:
    email: str
    # Left out when a user is printed, so it doesn't end up in logs.
    password_hash: str = field(repr=False)
    id: UUID = field(default_factory=uuid4)
    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))


class EmailAlreadyRegisteredError(Exception):
    """Raised when signing up with an email that another user has."""


class UserRepository(Protocol):
    """What the domain needs from storage, without saying how it is done."""

    def add(self, user: User) -> None: ...

    def get_by_email(self, email: str) -> User | None:
        """Return the user with this email, or None if there is none."""
        ...


class PasswordHasher(Protocol):
    """Turns a password into a hash that can't be turned back."""

    def hash(self, password: str) -> str: ...
