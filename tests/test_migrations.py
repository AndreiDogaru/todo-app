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

    command.upgrade(alembic_config, "head")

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
