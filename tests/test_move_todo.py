from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

# The todo routes need a login.
pytestmark = pytest.mark.usefixtures("logged_in")


def create(client: TestClient, *names: str) -> dict[str, str]:
    """Create todos in this order, and return their ids by name."""
    return {
        name: client.post("/todos", json={"name": name}).json()["id"] for name in names
    }


def order(client: TestClient) -> list[tuple[int, str]]:
    return [(todo["position"], todo["name"]) for todo in client.get("/todos").json()]


def numbered(names: str) -> list[tuple[int, str]]:
    return list(enumerate(names, start=1))


def test_new_todos_go_to_the_end(client: TestClient) -> None:
    create(client, "A", "B", "C")

    assert order(client) == numbered("ABC")


@pytest.mark.parametrize(
    ("name", "position", "expected"),
    [
        pytest.param("E", 1, "EABCD", id="last to first"),
        pytest.param("A", 5, "BCDEA", id="first to last"),
        pytest.param("C", 5, "ABDEC", id="down"),
        pytest.param("D", 2, "ADBCE", id="up"),
        pytest.param("C", 3, "ABCDE", id="same position"),
    ],
)
def test_moves_a_todo_and_shifts_the_others(
    client: TestClient, name: str, position: int, expected: str
) -> None:
    ids = create(client, "A", "B", "C", "D", "E")

    response = client.put(f"/todos/{ids[name]}/position", json={"position": position})

    assert response.status_code == 200
    assert response.json()["id"] == ids[name]
    assert response.json()["position"] == position
    assert order(client) == numbered(expected)


@pytest.mark.parametrize("position", [-1, 0, 4, "first", None])
def test_rejects_a_position_that_does_not_exist(
    client: TestClient, position: int | str | None
) -> None:
    ids = create(client, "A", "B", "C")

    response = client.put(f"/todos/{ids['A']}/position", json={"position": position})

    assert response.status_code == 422
    assert order(client) == numbered("ABC")


def test_explains_which_positions_exist(client: TestClient) -> None:
    ids = create(client, "A", "B", "C")

    response = client.put(f"/todos/{ids['A']}/position", json={"position": 4})

    assert response.json() == {"detail": "Position must be between 1 and 3"}


def test_returns_404_when_the_todo_does_not_exist(client: TestClient) -> None:
    create(client, "A")

    response = client.put(f"/todos/{uuid4()}/position", json={"position": 1})

    assert response.status_code == 404
    assert response.json() == {"detail": "Todo not found"}


def test_deleting_a_todo_closes_the_gap(client: TestClient) -> None:
    ids = create(client, "A", "B", "C")

    client.delete(f"/todos/{ids['B']}")

    assert order(client) == numbered("AC")
    create(client, "D")
    assert order(client) == numbered("ACD")


def test_renaming_and_marking_as_done_keep_the_position(client: TestClient) -> None:
    ids = create(client, "A", "B", "C")
    client.put(f"/todos/{ids['C']}/position", json={"position": 1})

    client.put(f"/todos/{ids['A']}", json={"name": "X"})
    client.put(f"/todos/{ids['A']}/done", json={"done": True})

    assert order(client) == numbered("CXB")


def test_filtering_keeps_the_order_and_the_positions(client: TestClient) -> None:
    ids = create(client, "A", "B", "C")
    client.put(f"/todos/{ids['C']}/position", json={"position": 1})
    client.put(f"/todos/{ids['B']}/done", json={"done": True})

    todos = client.get("/todos?done=false").json()

    assert [(todo["position"], todo["name"]) for todo in todos] == [(1, "C"), (2, "A")]
