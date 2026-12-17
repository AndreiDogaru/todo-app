"""Settings that differ per machine, read from the environment or a .env file."""

from typing import Annotated

from fastapi import Depends
from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # Signs the access tokens. Anyone who has it can log in as any user.
    secret_key: Annotated[SecretStr, Field(min_length=32)]


def get_settings() -> Settings:
    # The values come from the environment, which Pyright can't know.
    return Settings()  # pyright: ignore[reportCallIssue]


# "lifespan" reads them once at startup, so the app won't start if one is missing.
type SettingsDep = Annotated[Settings, Depends(get_settings, scope="lifespan")]
