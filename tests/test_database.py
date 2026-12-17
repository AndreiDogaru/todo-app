from pathlib import Path

import pytest
from sqlalchemy.exc import IntegrityError

from app import database


def test_rejects_a_row_that_refers_to_a_missing_one(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(database, "DATABASE_URL", f"sqlite:///{tmp_path / 'test.db'}")
    engine = database.connect()
    with engine.begin() as connection:
        connection.exec_driver_sql("CREATE TABLE owner (id INTEGER PRIMARY KEY)")
        connection.exec_driver_sql(
            "CREATE TABLE pet (owner_id INTEGER REFERENCES owner (id))"
        )

    with (
        pytest.raises(IntegrityError, match="FOREIGN KEY"),
        engine.begin() as connection,
    ):
        connection.exec_driver_sql("INSERT INTO pet VALUES (1)")

    engine.dispose()
