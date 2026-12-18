import pytest
from fastapi.testclient import TestClient

# client is logged in as one person, and other_user is someone else.
pytestmark = pytest.mark.usefixtures("logged_in")


def create(client: TestClient, name: str, headers: dict[str, str] | None = None) -> str:
    return client.post("/todos", json={"name": name}, headers=headers).json()["id"]


def names_and_positions(
    client: TestClient, headers: dict[str, str] | None = None
) -> list[tuple[str, int]]:
    todos = client.get("/todos", headers=headers).json()
    return [(todo["name"], todo["position"]) for todo in todos]


def test_each_person_sees_only_their_own_todos(
    client: TestClient, other_user: dict[str, str]
) -> None:
    create(client, "Mine")
    create(client, "Theirs", other_user)

    assert names_and_positions(client) == [("Mine", 1)]
    assert names_and_positions(client, other_user) == [("Theirs", 1)]


@pytest.mark.parametrize(
    ("method", "path", "body"),
    [
        ("GET", "", None),
        ("PUT", "", {"name": "Changed"}),
        ("PUT", "/done", {"done": True}),
        ("PUT", "/position", {"position": 1}),
        ("PUT", "/due-date", {"due_date": "2026-12-24"}),
        ("PUT", "/tags", {"tag_ids": []}),
        ("DELETE", "", None),
    ],
)
def test_someone_elses_todo_looks_like_it_does_not_exist(
    client: TestClient,
    other_user: dict[str, str],
    method: str,
    path: str,
    body: dict[str, object] | None,
) -> None:
    todo_id = create(client, "Mine")
    before = client.get(f"/todos/{todo_id}").json()

    response = client.request(
        method, f"/todos/{todo_id}{path}", json=body, headers=other_user
    )

    assert response.status_code == 404
    assert response.json() == {"detail": "Todo not found"}
    assert client.get(f"/todos/{todo_id}").json() == before


def test_new_todos_go_last_in_their_owners_list(
    client: TestClient, other_user: dict[str, str]
) -> None:
    create(client, "Mine 1")
    create(client, "Mine 2")

    create(client, "Theirs 1", other_user)

    assert names_and_positions(client, other_user) == [("Theirs 1", 1)]


def test_positions_only_count_your_own_todos(
    client: TestClient, other_user: dict[str, str]
) -> None:
    create(client, "Mine 1")
    create(client, "Mine 2")
    theirs = create(client, "Theirs", other_user)

    response = client.put(
        f"/todos/{theirs}/position", json={"position": 2}, headers=other_user
    )

    assert response.status_code == 422
    assert response.json() == {"detail": "Position must be between 1 and 1"}


def test_moving_and_deleting_leave_other_lists_alone(
    client: TestClient, other_user: dict[str, str]
) -> None:
    first = create(client, "Mine 1")
    create(client, "Mine 2")
    create(client, "Theirs 1", other_user)
    theirs = create(client, "Theirs 2", other_user)

    client.put(f"/todos/{first}/position", json={"position": 2})
    client.delete(f"/todos/{first}")

    assert names_and_positions(client) == [("Mine 2", 1)]
    assert names_and_positions(client, other_user) == [
        ("Theirs 1", 1),
        ("Theirs 2", 2),
    ]
    client.put(f"/todos/{theirs}/position", json={"position": 1}, headers=other_user)
    assert names_and_positions(client) == [("Mine 2", 1)]
