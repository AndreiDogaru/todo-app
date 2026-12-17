"""The database connection, shared by every feature."""

import sqlite3
from collections.abc import Iterator
from typing import Annotated

from fastapi import Depends
from sqlalchemy import Connection, Engine, event
from sqlmodel import Session, create_engine

# A file next to pyproject.toml, when the app is started from there.
DATABASE_URL = "sqlite:///todos.db"


def connect(*, enforce_foreign_keys: bool = True) -> Engine:
    engine = create_engine(DATABASE_URL)

    # Let one transaction run at a time. Otherwise two requests could read the same
    # positions and overwrite each other's changes. Recipe from the SQLAlchemy docs.
    @event.listens_for(engine, "connect")
    def stop_driver_transactions(connection: sqlite3.Connection, _: object) -> None:
        connection.isolation_level = None

    @event.listens_for(engine, "begin")
    def begin_immediate(connection: Connection) -> None:
        connection.exec_driver_sql("BEGIN IMMEDIATE")

    if enforce_foreign_keys:
        # SQLite ignores foreign keys unless each connection asks for them.
        @event.listens_for(engine, "connect")
        def turn_on_foreign_keys(connection: sqlite3.Connection, _: object) -> None:
            connection.execute("PRAGMA foreign_keys = ON")

    return engine


def get_engine() -> Iterator[Engine]:
    """Open the database when the app starts, and close it when the app stops."""
    engine = connect()
    yield engine
    engine.dispose()


type EngineDep = Annotated[Engine, Depends(get_engine, scope="lifespan")]


def get_session(engine: EngineDep) -> Iterator[Session]:
    """Run each request in one transaction: save everything, or nothing on error."""
    with Session(engine) as session:
        yield session
        session.commit()


# "function" saves before the response is sent, so a 200 means it really was saved.
type SessionDep = Annotated[Session, Depends(get_session, scope="function")]
