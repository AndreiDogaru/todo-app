"""API layer: translates between HTTP and the application layer."""

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, status
from pydantic import AfterValidator, BaseModel, EmailStr, Field, SecretStr

from app.database import SessionDep
from app.users.application import UserService
from app.users.domain import PasswordHasher, UserRepository
from app.users.infrastructure import SqlUserRepository, password_hasher

router = APIRouter(prefix="/users", tags=["users"])


def get_user_repository(session: SessionDep) -> UserRepository:
    return SqlUserRepository(session)


type UserRepositoryDep = Annotated[UserRepository, Depends(get_user_repository)]


def get_password_hasher() -> PasswordHasher:
    return password_hasher


type PasswordHasherDep = Annotated[PasswordHasher, Depends(get_password_hasher)]


def get_user_service(
    repository: UserRepositoryDep, hasher: PasswordHasherDep
) -> UserService:
    return UserService(repository, hasher)


type UserServiceDep = Annotated[UserService, Depends(get_user_service)]


# Lowercase, so the same address can't be registered twice with different capitals.
type Email = Annotated[EmailStr, AfterValidator(str.lower)]


class SignUpRequest(BaseModel):
    email: Email
    # SecretStr shows up as "**********" if it is ever printed or logged.
    password: Annotated[SecretStr, Field(min_length=8, max_length=128)]


class SignUpResponse(BaseModel):
    id: UUID


@router.post("", status_code=status.HTTP_201_CREATED)
def sign_up(body: SignUpRequest, service: UserServiceDep) -> SignUpResponse:
    user_id = service.sign_up(body.email, body.password.get_secret_value())
    return SignUpResponse(id=user_id)
