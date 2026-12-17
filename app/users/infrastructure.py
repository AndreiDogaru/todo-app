"""Infrastructure layer: how users are stored, and how passwords and tokens work."""

from datetime import UTC, datetime, timedelta
from uuid import UUID

import jwt
from pwdlib import PasswordHash
from sqlmodel import Field, Session, SQLModel, col, delete, select

from app.users.domain import InvalidTokenError, Login, User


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


class LoginRow(SQLModel, table=True):
    """The logins table, with one row for each place where a user is logged in."""

    __tablename__ = "logins"  # pyright: ignore[reportAssignmentType]

    id: str = Field(primary_key=True)
    user_id: str = Field(foreign_key="users.id")
    secret_hash: str
    expires_at: datetime

    def to_login(self) -> Login:
        return Login(
            id=UUID(self.id),
            user_id=UUID(self.user_id),
            secret_hash=self.secret_hash,
            expires_at=self.expires_at,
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

    def get(self, user_id: UUID) -> User | None:
        row = self._session.get(UserRow, str(user_id))
        return row.to_user() if row else None

    def get_by_email(self, email: str) -> User | None:
        row = self._session.exec(select(UserRow).where(UserRow.email == email)).first()
        return row.to_user() if row else None


class SqlLoginRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def add(self, login: Login) -> None:
        self._session.add(
            LoginRow(
                id=str(login.id),
                user_id=str(login.user_id),
                secret_hash=login.secret_hash,
                expires_at=login.expires_at,
            )
        )

    def get(self, login_id: UUID) -> Login | None:
        row = self._session.get(LoginRow, str(login_id))
        return row.to_login() if row else None

    def update(self, login: Login) -> None:
        row = self._session.get_one(LoginRow, str(login.id))
        row.secret_hash = login.secret_hash
        row.expires_at = login.expires_at

    def delete(self, login: Login) -> None:
        self._session.delete(self._session.get_one(LoginRow, str(login.id)))

    def delete_expired(self) -> None:
        now = datetime.now(UTC)
        self._session.exec(delete(LoginRow).where(col(LoginRow.expires_at) <= now))


# Argon2, with the library's recommended settings.
password_hasher = PasswordHash.recommended()


class JwtAccessTokens:
    """Signed tokens. Anyone can read what's inside, but only we can create them."""

    _algorithm = "HS256"
    _lifetime = timedelta(minutes=30)

    def __init__(self, secret_key: str) -> None:
        self._secret_key = secret_key

    def create(self, user_id: UUID) -> str:
        # "sub" (subject) and "exp" (expires) are standard names in JWTs.
        claims = {"sub": str(user_id), "exp": datetime.now(UTC) + self._lifetime}
        return jwt.encode(claims, self._secret_key, algorithm=self._algorithm)

    def read(self, token: str) -> UUID:
        try:
            claims = jwt.decode(
                token,
                self._secret_key,
                algorithms=[self._algorithm],
                options={"require": ["sub", "exp"]},
            )
            return UUID(claims["sub"])
        except (jwt.InvalidTokenError, ValueError) as error:
            raise InvalidTokenError from error
