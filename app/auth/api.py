"""API layer: translates between HTTP and the application layer."""

from typing import Annotated, Literal, Self
from uuid import UUID

from fastapi import APIRouter, Depends, status
from fastapi.responses import JSONResponse
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from pydantic import AfterValidator, BaseModel, EmailStr, Field, SecretStr

from app.auth.application import AuthService, Tokens
from app.auth.domain import (
    AccessTokens,
    LoginRepository,
    PasswordHasher,
    User,
    UserRepository,
)
from app.auth.infrastructure import (
    JwtAccessTokens,
    SqlLoginRepository,
    SqlUserRepository,
    password_hasher,
)
from app.database import SessionDep
from app.settings import SettingsDep

router = APIRouter(prefix="/auth", tags=["auth"])


def get_user_repository(session: SessionDep) -> UserRepository:
    return SqlUserRepository(session)


type UserRepositoryDep = Annotated[UserRepository, Depends(get_user_repository)]


def get_login_repository(session: SessionDep) -> LoginRepository:
    return SqlLoginRepository(session)


type LoginRepositoryDep = Annotated[LoginRepository, Depends(get_login_repository)]


def get_password_hasher() -> PasswordHasher:
    return password_hasher


type PasswordHasherDep = Annotated[PasswordHasher, Depends(get_password_hasher)]


def get_access_tokens(settings: SettingsDep) -> AccessTokens:
    return JwtAccessTokens(settings.secret_key.get_secret_value())


type AccessTokensDep = Annotated[AccessTokens, Depends(get_access_tokens)]


def get_auth_service(
    repository: UserRepositoryDep,
    logins: LoginRepositoryDep,
    hasher: PasswordHasherDep,
    access_tokens: AccessTokensDep,
) -> AuthService:
    return AuthService(repository, logins, hasher, access_tokens)


type AuthServiceDep = Annotated[AuthService, Depends(get_auth_service)]


# Reads the token from the "Authorization: Bearer ..." header, or answers with a 401.
# It also adds the Authorize button to /docs, which logs in through tokenUrl.
read_bearer_token = OAuth2PasswordBearer(tokenUrl="auth/login")


def get_current_user(
    token: Annotated[str, Depends(read_bearer_token)], service: AuthServiceDep
) -> User:
    return service.get_by_token(token)


# Add this to a route to require a logged-in user.
type CurrentUserDep = Annotated[User, Depends(get_current_user)]


# Lowercase, so the same address can't be registered twice with different capitals.
type Email = Annotated[EmailStr, AfterValidator(str.lower)]


class SignUpRequest(BaseModel):
    email: Email
    # SecretStr shows up as "**********" if it is ever printed or logged.
    password: Annotated[SecretStr, Field(min_length=8, max_length=128)]


class SignUpResponse(BaseModel):
    id: UUID


class TokensResponse(BaseModel):
    """The names are set by the OAuth2 standard."""

    access_token: str
    refresh_token: str
    token_type: Literal["bearer"] = "bearer"

    @classmethod
    def from_tokens(cls, tokens: Tokens) -> Self:
        return cls(access_token=tokens.access_token, refresh_token=tokens.refresh_token)


class RefreshTokenRequest(BaseModel):
    refresh_token: SecretStr


class UserResponse(BaseModel):
    id: UUID
    email: str


@router.post("/signup", status_code=status.HTTP_201_CREATED)
def sign_up(body: SignUpRequest, service: AuthServiceDep) -> SignUpResponse:
    user_id = service.sign_up(body.email, body.password.get_secret_value())
    return SignUpResponse(id=user_id)


@router.post("/login")
def log_in(
    form: Annotated[OAuth2PasswordRequestForm, Depends()], service: AuthServiceDep
) -> TokensResponse:
    # OAuth2 calls it "username", but we expect the email. Saved ones are lowercase.
    tokens = service.log_in(form.username.lower(), form.password)
    return TokensResponse.from_tokens(tokens)


def invalid_token_response() -> JSONResponse:
    return JSONResponse(
        status_code=status.HTTP_401_UNAUTHORIZED,
        content={"detail": "Invalid or expired token"},
        headers={"WWW-Authenticate": "Bearer"},
    )


# response_model describes the success case, because the return type has two cases.
@router.post("/refresh", response_model=TokensResponse)
def refresh(
    body: RefreshTokenRequest, service: AuthServiceDep
) -> TokensResponse | JSONResponse:
    tokens = service.refresh(body.refresh_token.get_secret_value())
    if tokens is None:
        return invalid_token_response()
    return TokensResponse.from_tokens(tokens)


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def log_out(body: RefreshTokenRequest, service: AuthServiceDep) -> None:
    service.log_out(body.refresh_token.get_secret_value())


@router.get("/me")
def get_me(user: CurrentUserDep) -> UserResponse:
    return UserResponse(id=user.id, email=user.email)
