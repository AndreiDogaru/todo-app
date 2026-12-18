from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

# The todo routes need a login.
pytestmark = pytest.mark.usefixtures("logged_in")


def create(client: TestClient, name: str) -> str:
    return client.post("/todos", json={"name": name}).json()["id"]


def test_a_new_todo_is_not_done(client: TestClient) -> None:
    todo_id = create(client, "Learn FastAPI")

    assert client.get(f"/todos/{todo_id}").json()["done"] is False


def test_marks_a_todo_as_done_and_back(client: TestClient) -> None:
    todo_id = create(client, "Learn FastAPI")
    before = client.get(f"/todos/{todo_id}").json()

    response = client.put(f"/todos/{todo_id}/done", json={"done": True})

    assert response.status_code == 200
    # Only "done" differs: in particular, the name is left alone.
    assert response.json() == {**before, "done": True}
    assert client.get(f"/todos/{todo_id}").json() == response.json()

    response = client.put(f"/todos/{todo_id}/done", json={"done": False})

    assert response.status_code == 200
    assert response.json() == before


def test_marking_a_done_todo_as_done_again_changes_nothing(client: TestClient) -> None:
    todo_id = create(client, "Learn FastAPI")
    first = client.put(f"/todos/{todo_id}/done", json={"done": True})

    second = client.put(f"/todos/{todo_id}/done", json={"done": True})

    assert second.status_code == 200
    assert second.json() == first.json()


def test_renaming_keeps_a_todo_done(client: TestClient) -> None:
    todo_id = create(client, "Old name")
    client.put(f"/todos/{todo_id}/done", json={"done": True})

    response = client.put(f"/todos/{todo_id}", json={"name": "New name"})

    assert response.json()["name"] == "New name"
    assert response.json()["done"] is True


def test_returns_404_when_the_todo_does_not_exist(client: TestClient) -> None:
    response = client.put(f"/todos/{uuid4()}/done", json={"done": True})

    assert response.status_code == 404
    assert response.json() == {"detail": "Todo not found"}


@pytest.mark.parametrize("body", [{}, {"done": None}, {"done": "maybe"}])
def test_rejects_a_missing_or_invalid_value(
    client: TestClient, body: dict[str, str | None]
) -> None:
    todo_id = create(client, "Learn FastAPI")
    before = client.get(f"/todos/{todo_id}").json()

    response = client.put(f"/todos/{todo_id}/done", json=body)

    assert response.status_code == 422
    assert client.get(f"/todos/{todo_id}").json() == before


@pytest.mark.parametrize(
    ("query", "expected"),
    [
        ("", ["Done", "Open"]),
        ("?done=true", ["Done"]),
        ("?done=false", ["Open"]),
    ],
)
def test_filters_the_list_by_done(
    client: TestClient, query: str, expected: list[str]
) -> None:
    done_id = create(client, "Done")
    create(client, "Open")
    client.put(f"/todos/{done_id}/done", json={"done": True})

    response = client.get(f"/todos{query}")

    assert response.status_code == 200
    assert [todo["name"] for todo in response.json()] == expected


def test_rejects_an_invalid_filter(client: TestClient) -> None:
    assert client.get("/todos?done=maybe").status_code == 422
