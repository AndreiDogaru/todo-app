from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from app.main import app


@pytest.mark.parametrize("key", [None, "too-short"])
def test_the_app_does_not_start_without_a_proper_secret_key(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, key: str | None
) -> None:
    monkeypatch.chdir(tmp_path)  # so a real .env file isn't found
    monkeypatch.delenv("SECRET_KEY", raising=False)
    if key is not None:
        monkeypatch.setenv("SECRET_KEY", key)

    with pytest.raises(ValidationError, match="secret_key"), TestClient(app):
        pass
