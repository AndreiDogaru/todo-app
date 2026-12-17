"""Application layer: the things a user can do, one method per use case."""

from dataclasses import dataclass
from uuid import UUID

from app.users.domain import (
    AccessTokens,
    EmailAlreadyRegisteredError,
    IncorrectCredentialsError,
    InvalidTokenError,
    Login,
    LoginRepository,
    PasswordHasher,
    User,
    UserRepository,
    split_refresh_token,
)


@dataclass(frozen=True, kw_only=True)
class Tokens:
    access_token: str
    refresh_token: str


class UserService:
    def __init__(
        self,
        repository: UserRepository,
        logins: LoginRepository,
        hasher: PasswordHasher,
        access_tokens: AccessTokens,
    ) -> None:
        self._repository = repository
        self._logins = logins
        self._hasher = hasher
        self._access_tokens = access_tokens

    def sign_up(self, email: str, password: str) -> UUID:
        # Hashing is slow on purpose, so do it before the database is in use.
        password_hash = self._hasher.hash(password)
        if self._repository.get_by_email(email) is not None:
            raise EmailAlreadyRegisteredError
        user = User(email=email, password_hash=password_hash)
        self._repository.add(user)
        return user.id

    def log_in(self, email: str, password: str) -> Tokens:
        user = self._repository.get_by_email(email)
        if user is None or not self._hasher.verify(password, user.password_hash):
            raise IncorrectCredentialsError
        # Nobody can use these any more. This is a handy moment to clear them out.
        self._logins.delete_expired()
        login, refresh_token = Login.start(user.id)
        self._logins.add(login)
        return Tokens(
            access_token=self._access_tokens.create(user.id),
            refresh_token=refresh_token,
        )

    def refresh(self, refresh_token: str) -> Tokens | None:
        """Swap a refresh token for new tokens. Return None if it was already used."""
        login_id, secret = split_refresh_token(refresh_token)
        login = self._logins.get(login_id)
        if login is None or login.has_expired():
            raise InvalidTokenError
        if not login.has_secret(secret):
            # An old token is back, so someone may have stolen it. Cancel the login.
            # Don't raise here: an error would undo the delete.
            self._logins.delete(login)
            return None
        new_refresh_token = login.renew()
        self._logins.update(login)
        return Tokens(
            access_token=self._access_tokens.create(login.user_id),
            refresh_token=new_refresh_token,
        )

    def log_out(self, refresh_token: str) -> None:
        """Cancel the login that this token belongs to, if it still exists."""
        login_id, _ = split_refresh_token(refresh_token)
        login = self._logins.get(login_id)
        if login is not None:
            self._logins.delete(login)

    def get_by_token(self, token: str) -> User:
        user = self._repository.get(self._access_tokens.read(token))
        if user is None:
            raise InvalidTokenError
        return user
