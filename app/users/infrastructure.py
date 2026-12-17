"""Infrastructure layer: how users are stored and passwords are hashed."""

from datetime import datetime
from uuid import UUID

from pwdlib import PasswordHash
from sqlmodel import Field, Session, SQLModel, select

from app.users.domain import User


class UserRow(SQLModel, table=True):
    """The users table. Separate from User, so the domain stays free of SQL."""

    # Plural, because "user" is a reserved word in some databases.
    __tablename__ = "users"  # pyright: ignore[reportAssignmentType]

    # Text, because SQLModel would store a UUID without its dashes in SQLite.
    id: str = Field(primary_key=True)
    email: str = Field(index=True, unique=True)
    password_hash: str
    created_at: datetime

    def to_user(self) -> User:
        return User(
            id=UUID(self.id),
            email=self.email,
            password_hash=self.password_hash,
            created_at=self.created_at,
        )


class SqlUserRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def add(self, user: User) -> None:
        self._session.add(
            UserRow(
                id=str(user.id),
                email=user.email,
                password_hash=user.password_hash,
                created_at=user.created_at,
            )
        )

    def get_by_email(self, email: str) -> User | None:
        row = self._session.exec(select(UserRow).where(UserRow.email == email)).first()
        return row.to_user() if row else None


# Argon2, with the library's recommended settings.
password_hasher = PasswordHash.recommended()
