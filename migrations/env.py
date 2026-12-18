"""Alembic runs this file for every command, to connect to the database."""

import logging
from typing import Any, Literal

from alembic import context
from sqlalchemy.types import TypeDecorator
from sqlmodel import SQLModel

from app.auth import infrastructure as auth  # noqa: F401  # pyright: ignore[reportUnusedImport]
from app.database import connect

# Import every module that defines tables, so autogenerate can see them.
from app.tags import infrastructure as tags  # noqa: F401  # pyright: ignore[reportUnusedImport]
from app.todos import infrastructure as todos  # noqa: F401  # pyright: ignore[reportUnusedImport]

logging.basicConfig(level=logging.INFO, format="%(message)s")
logging.getLogger("alembic.runtime.plugins").setLevel(logging.WARNING)


def render_item(kind: str, item: Any, _: object) -> str | Literal[False]:
    """Write SQLModel's own column types as the plain SQLAlchemy types they wrap."""
    if kind == "type" and isinstance(item, TypeDecorator):
        return f"sa.{item.impl_instance!r}"
    return False  # Let Alembic write everything else.


# Rebuilding a table deletes the old one for a moment. With foreign keys on, that could
# fail, or delete the rows in other tables that refer to it.
engine = connect(enforce_foreign_keys=False)
try:
    with engine.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=SQLModel.metadata,
            render_item=render_item,
            # SQLite can't change most columns in place, so Alembic rebuilds the table.
            render_as_batch=True,
            # Undo the whole migration if any step of it fails.
            transactional_ddl=True,
        )
        with context.begin_transaction():
            context.run_migrations()
finally:
    # Close the database even when a migration fails.
    engine.dispose()
