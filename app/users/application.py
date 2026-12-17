"""Application layer: the things a user can do, one method per use case."""

from uuid import UUID

from app.users.domain import (
    EmailAlreadyRegisteredError,
    PasswordHasher,
    User,
    UserRepository,
)


class UserService:
    def __init__(self, repository: UserRepository, hasher: PasswordHasher) -> None:
        self._repository = repository
        self._hasher = hasher

    def sign_up(self, email: str, password: str) -> UUID:
        # Hashing is slow on purpose, so do it before the database is in use.
        password_hash = self._hasher.hash(password)
        if self._repository.get_by_email(email) is not None:
            raise EmailAlreadyRegisteredError
        user = User(email=email, password_hash=password_hash)
        self._repository.add(user)
        return user.id
