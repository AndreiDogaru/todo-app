"""The database connection, shared by every feature."""

from collections.abc import Iterator
from typing import Annotated

from fastapi import Depends
from sqlalchemy import Engine
from sqlmodel import Session, SQLModel, create_engine

# A file next to pyproject.toml, when the app is started from there.
DATABASE_URL = "sqlite:///todos.db"


def get_engine() -> Iterator[Engine]:
    """Open the database when the app starts, and close it when the app stops."""
    engine = create_engine(DATABASE_URL)
    # Creates missing tables only. It never changes a table that already exists.
    SQLModel.metadata.create_all(engine)
    yield engine
    engine.dispose()


type EngineDep = Annotated[Engine, Depends(get_engine, scope="lifespan")]


def get_session(engine: EngineDep) -> Iterator[Session]:
    """Give each request its own session, and close it afterwards."""
    with Session(engine) as session:
        yield session


type SessionDep = Annotated[Session, Depends(get_session)]
