import pytest
from alembic import command
from alembic.config import Config

from app.database import connect


def test_migrations_match_the_tables_in_the_code(alembic_config: Config) -> None:
    command.upgrade(alembic_config, "head")

    command.check(alembic_config)  # raises if a migration is missing


def test_existing_todos_get_positions_from_oldest_to_newest(
    alembic_config: Config,
) -> None:
    command.upgrade(alembic_config, "10a6910d9901")  # before positions existed
    engine = connect()
    with engine.begin() as connection:
        connection.exec_driver_sql(
            "INSERT INTO todo (id, name, done, created_at) VALUES"
            " ('a', 'Newest', 0, '2026-01-03 00:00:00.000000'),"
            " ('b', 'Oldest', 1, '2026-01-01 00:00:00.000000'),"
            " ('c', 'Middle', 0, '2026-01-02 00:00:00.000000')"
        )

    command.upgrade(alembic_config, "c30c835435e6")  # adds positions

    with engine.begin() as connection:
        rows = connection.exec_driver_sql(
            "SELECT position, name, done FROM todo ORDER BY position"
        ).all()
    engine.dispose()
    assert [tuple(row) for row in rows] == [
        (1, "Oldest", 1),
        (2, "Middle", 0),
        (3, "Newest", 0),
    ]


BEFORE_OWNERS = "937b618ad3a9"


def test_existing_todos_go_to_the_first_user(alembic_config: Config) -> None:
    command.upgrade(alembic_config, BEFORE_OWNERS)
    engine = connect()
    with engine.begin() as connection:
        connection.exec_driver_sql(
            "INSERT INTO users (id, email, password_hash, created_at) VALUES"
            " ('second', 'ben@example.com', 'x', '2026-02-01 00:00:00.000000'),"
            " ('first', 'ana@example.com', 'x', '2026-01-01 00:00:00.000000')"
        )
        connection.exec_driver_sql(
            "INSERT INTO todo (id, name, done, created_at, position) VALUES"
            " ('a', 'Milk', 0, '2026-01-02 00:00:00.000000', 1),"
            " ('b', 'Eggs', 1, '2026-01-03 00:00:00.000000', 2)"
        )

    command.upgrade(alembic_config, "head")

    with engine.begin() as connection:
        rows = connection.exec_driver_sql(
            "SELECT id, owner_id FROM todo ORDER BY id"
        ).all()
    engine.dispose()
    assert [tuple(row) for row in rows] == [("a", "first"), ("b", "first")]


def test_stops_when_todos_have_nobody_to_belong_to(alembic_config: Config) -> None:
    command.upgrade(alembic_config, BEFORE_OWNERS)
    engine = connect()
    with engine.begin() as connection:
        connection.exec_driver_sql(
            "INSERT INTO todo (id, name, done, created_at, position)"
            " VALUES ('a', 'Milk', 0, '2026-01-02 00:00:00.000000', 1)"
        )

    with pytest.raises(RuntimeError, match="Sign up"):
        command.upgrade(alembic_config, "head")

    # The database is left as it was, with the todo and without the new column.
    with engine.begin() as connection:
        version = connection.exec_driver_sql(
            "SELECT version_num FROM alembic_version"
        ).scalar()
        columns = connection.exec_driver_sql("PRAGMA table_info(todo)").all()
        todos = connection.exec_driver_sql("SELECT count(*) FROM todo").scalar()
    engine.dispose()
    assert version == BEFORE_OWNERS
    assert "owner_id" not in [column.name for column in columns]
    assert todos == 1


def test_downgrading_keeps_the_todos(alembic_config: Config) -> None:
    command.upgrade(alembic_config, "head")
    engine = connect()
    with engine.begin() as connection:
        connection.exec_driver_sql(
            "INSERT INTO users (id, email, password_hash, created_at)"
            " VALUES ('first', 'ana@example.com', 'x', '2026-01-01 00:00:00.000000')"
        )
        connection.exec_driver_sql(
            "INSERT INTO todo (id, owner_id, name, done, created_at, position)"
            " VALUES ('a', 'first', 'Milk', 0, '2026-01-02 00:00:00.000000', 1)"
        )

    command.downgrade(alembic_config, BEFORE_OWNERS)

    with engine.begin() as connection:
        rows = connection.exec_driver_sql("SELECT id, name FROM todo").all()
    engine.dispose()
    assert [tuple(row) for row in rows] == [("a", "Milk")]
