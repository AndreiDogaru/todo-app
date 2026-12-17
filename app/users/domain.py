"""Domain layer: what a user is. Knows nothing about FastAPI or storage."""

import secrets
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from hashlib import sha256
from typing import Protocol, Self
from uuid import UUID, uuid4


@dataclass(kw_only=True)
class User:
    email: str
    # Left out when a user is printed, so it doesn't end up in logs.
    password_hash: str = field(repr=False)
    id: UUID = field(default_factory=uuid4)
    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))


# How long a login lasts without being used.
LOGIN_LIFETIME = timedelta(days=30)


@dataclass(kw_only=True)
class Login:
    """One place where a user is logged in, such as their phone or laptop."""

    user_id: UUID
    secret_hash: str = field(repr=False)
    expires_at: datetime
    id: UUID = field(default_factory=uuid4)

    @classmethod
    def start(cls, user_id: UUID) -> tuple[Self, str]:
        """Return the login and its refresh token: "<login id>.<secret>".

        This is the only time the token is available, because we keep just a hash.
        """
        secret = secrets.token_urlsafe(32)
        login = cls(
            user_id=user_id,
            secret_hash=hash_secret(secret),
            expires_at=datetime.now(UTC) + LOGIN_LIFETIME,
        )
        return login, f"{login.id}.{secret}"

    def renew(self) -> str:
        """Return a new refresh token. The previous one stops working."""
        secret = secrets.token_urlsafe(32)
        self.secret_hash = hash_secret(secret)
        self.expires_at = datetime.now(UTC) + LOGIN_LIFETIME
        return f"{self.id}.{secret}"

    def has_expired(self) -> bool:
        return self.expires_at <= datetime.now(UTC)

    def has_secret(self, secret: str) -> bool:
        """Tell whether this is the current secret, and not an earlier or made-up one."""
        return secrets.compare_digest(self.secret_hash, hash_secret(secret))


def split_refresh_token(token: str) -> tuple[UUID, str]:
    """Return the login id and the secret, or raise InvalidTokenError."""
    login_id, _, secret = token.partition(".")
    try:
        return UUID(login_id), secret
    except ValueError as error:
        raise InvalidTokenError from error


def hash_secret(secret: str) -> str:
    """Hash a random secret. Unlike a password, it can't be guessed, so fast is fine."""
    return sha256(secret.encode()).hexdigest()


class EmailAlreadyRegisteredError(Exception):
    """Raised when signing up with an email that another user has."""


class IncorrectCredentialsError(Exception):
    """Raised when logging in with an unknown email or a wrong password."""


class InvalidTokenError(Exception):
    """Raised when a token is expired, forged or otherwise unusable."""


class UserRepository(Protocol):
    """What the domain needs from storage, without saying how it is done."""

    def add(self, user: User) -> None: ...

    def get(self, user_id: UUID) -> User | None:
        """Return the user with this id, or None if there is none."""
        ...

    def get_by_email(self, email: str) -> User | None:
        """Return the user with this email, or None if there is none."""
        ...


class LoginRepository(Protocol):
    """Where logins are kept."""

    def add(self, login: Login) -> None: ...

    def get(self, login_id: UUID) -> Login | None:
        """Return the login with this id, or None if there is none."""
        ...

    def update(self, login: Login) -> None: ...

    def delete(self, login: Login) -> None: ...

    def delete_expired(self) -> None: ...


class PasswordHasher(Protocol):
    """Turns a password into a hash that can't be turned back."""

    def hash(self, password: str) -> str: ...

    def verify(self, password: str, hash: str) -> bool:
        """Tell whether this is the password that the hash was made from."""
        ...


class AccessTokens(Protocol):
    """Creates and reads the tokens that prove who is logged in."""

    def create(self, user_id: UUID) -> str: ...

    def read(self, token: str) -> UUID:
        """Return the user's id, or raise InvalidTokenError."""
        ...
