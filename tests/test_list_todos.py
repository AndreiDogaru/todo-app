import pytest
from fastapi.testclient import TestClient

# The todo routes need a login.
pytestmark = pytest.mark.usefixtures("logged_in")


def test_returns_an_empty_list_when_there_are_no_todos(client: TestClient) -> None:
    response = client.get("/todos")

    assert response.status_code == 200
    assert response.json() == []


def test_returns_every_todo_in_the_order_they_were_created(client: TestClient) -> None:
    first_id = client.post("/todos", json={"name": "First"}).json()["id"]
    second_id = client.post("/todos", json={"name": "Second"}).json()["id"]

    response = client.get("/todos")

    assert response.status_code == 200
    assert [(todo["id"], todo["name"]) for todo in response.json()] == [
        (first_id, "First"),
        (second_id, "Second"),
    ]


def test_returns_every_field_of_a_todo(client: TestClient) -> None:
    client.post("/todos", json={"name": "Learn FastAPI"})

    response = client.get("/todos")

    assert response.status_code == 200
    [todo] = response.json()
    assert todo.keys() == {
        "id",
        "name",
        "done",
        "position",
        "due_date",
        "tags",
        "created_at",
    }
