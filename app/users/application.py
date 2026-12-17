"""Application layer: the things a user can do, one method per use case."""

from uuid import UUID

from app.users.domain import (
    AccessTokens,
    EmailAlreadyRegisteredError,
    IncorrectCredentialsError,
    InvalidTokenError,
    PasswordHasher,
    User,
    UserRepository,
)


class UserService:
    def __init__(
        self, repository: UserRepository, hasher: PasswordHasher, tokens: AccessTokens
    ) -> None:
        self._repository = repository
        self._hasher = hasher
        self._tokens = tokens

    def sign_up(self, email: str, password: str) -> UUID:
        # Hashing is slow on purpose, so do it before the database is in use.
        password_hash = self._hasher.hash(password)
        if self._repository.get_by_email(email) is not None:
            raise EmailAlreadyRegisteredError
        user = User(email=email, password_hash=password_hash)
        self._repository.add(user)
        return user.id

    def log_in(self, email: str, password: str) -> str:
        """Return an access token."""
        user = self._repository.get_by_email(email)
        if user is None or not self._hasher.verify(password, user.password_hash):
            raise IncorrectCredentialsError
        return self._tokens.create(user.id)

    def get_by_token(self, token: str) -> User:
        user = self._repository.get(self._tokens.read(token))
        if user is None:
            raise InvalidTokenError
        return user
