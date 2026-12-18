from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

# The todo routes need a login.
pytestmark = pytest.mark.usefixtures("logged_in")


def test_changes_the_name(client: TestClient) -> None:
    todo_id = client.post("/todos", json={"name": "Old name"}).json()["id"]
    [before] = client.get("/todos").json()

    response = client.put(f"/todos/{todo_id}", json={"name": "New name"})

    assert response.status_code == 200
    # Only the name differs: the id and creation time stay the same.
    assert response.json() == {**before, "name": "New name"}
    assert client.get("/todos").json() == [response.json()]


def test_leaves_other_todos_and_their_order_unchanged(client: TestClient) -> None:
    first_id = client.post("/todos", json={"name": "First"}).json()["id"]
    client.post("/todos", json={"name": "Second"})
    [first, second] = client.get("/todos").json()

    response = client.put(f"/todos/{first_id}", json={"name": "Renamed"})

    assert response.status_code == 200
    assert client.get("/todos").json() == [{**first, "name": "Renamed"}, second]


def test_trims_whitespace_around_the_name(client: TestClient) -> None:
    todo_id = client.post("/todos", json={"name": "Old name"}).json()["id"]

    response = client.put(f"/todos/{todo_id}", json={"name": "  New name  "})

    assert response.status_code == 200
    assert response.json()["name"] == "New name"


def test_returns_404_when_the_todo_does_not_exist(client: TestClient) -> None:
    client.post("/todos", json={"name": "Existing"})
    before = client.get("/todos").json()

    response = client.put(f"/todos/{uuid4()}", json={"name": "New name"})

    assert response.status_code == 404
    assert response.json() == {"detail": "Todo not found"}
    assert client.get("/todos").json() == before


@pytest.mark.parametrize("body", [{}, {"name": ""}, {"name": "   "}])
def test_rejects_a_missing_or_blank_name(
    client: TestClient, body: dict[str, str]
) -> None:
    todo_id = client.post("/todos", json={"name": "Old name"}).json()["id"]
    before = client.get("/todos").json()

    response = client.put(f"/todos/{todo_id}", json=body)

    assert response.status_code == 422
    assert client.get("/todos").json() == before
