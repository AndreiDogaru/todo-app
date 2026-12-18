from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

# The todo routes need a login.
pytestmark = pytest.mark.usefixtures("logged_in")


def create(client: TestClient, name: str, due_date: str | None = None) -> str:
    body = {"name": name} if due_date is None else {"name": name, "due_date": due_date}
    return client.post("/todos", json=body).json()["id"]


def names(client: TestClient, **filters: str) -> list[str]:
    return [todo["name"] for todo in client.get("/todos", params=filters).json()]


# Creating


def test_a_new_todo_has_no_due_date_unless_given_one(client: TestClient) -> None:
    todo_id = create(client, "Someday")

    assert client.get(f"/todos/{todo_id}").json()["due_date"] is None


def test_creates_a_todo_with_a_due_date(client: TestClient) -> None:
    todo_id = create(client, "Buy presents", "2026-12-24")

    assert client.get(f"/todos/{todo_id}").json()["due_date"] == "2026-12-24"


@pytest.mark.parametrize(
    "due_date",
    [
        pytest.param("2026-02-30", id="day that doesn't exist"),
        pytest.param("tomorrow", id="not a date"),
        pytest.param("24/12/2026", id="wrong format"),
        pytest.param("2026-12-24T10:00:00", id="date and time"),
    ],
)
def test_rejects_an_invalid_due_date_when_creating(
    client: TestClient, due_date: str
) -> None:
    response = client.post(
        "/todos", json={"name": "Buy presents", "due_date": due_date}
    )

    assert response.status_code == 422
    assert client.get("/todos").json() == []


# Setting and removing


def test_sets_a_due_date(client: TestClient) -> None:
    todo_id = create(client, "Buy presents")

    response = client.put(f"/todos/{todo_id}/due-date", json={"due_date": "2026-12-24"})

    assert response.status_code == 200
    assert response.json()["id"] == todo_id
    assert response.json()["due_date"] == "2026-12-24"
    assert client.get(f"/todos/{todo_id}").json()["due_date"] == "2026-12-24"


def test_changes_a_due_date(client: TestClient) -> None:
    todo_id = create(client, "Buy presents", "2026-12-24")

    client.put(f"/todos/{todo_id}/due-date", json={"due_date": "2026-12-20"})

    assert client.get(f"/todos/{todo_id}").json()["due_date"] == "2026-12-20"


def test_removes_a_due_date(client: TestClient) -> None:
    todo_id = create(client, "Buy presents", "2026-12-24")

    response = client.put(f"/todos/{todo_id}/due-date", json={"due_date": None})

    assert response.status_code == 200
    assert client.get(f"/todos/{todo_id}").json()["due_date"] is None


def test_changing_the_due_date_keeps_everything_else(client: TestClient) -> None:
    create(client, "First")
    todo_id = create(client, "Buy presents")
    client.put(f"/todos/{todo_id}/done", json={"done": True})
    before = client.get(f"/todos/{todo_id}").json()

    client.put(f"/todos/{todo_id}/due-date", json={"due_date": "2026-12-24"})

    after = client.get(f"/todos/{todo_id}").json()
    assert after == {**before, "due_date": "2026-12-24"}


@pytest.mark.parametrize(
    "body",
    [
        pytest.param({"due_date": "2026-02-30"}, id="day that doesn't exist"),
        pytest.param({"due_date": "tomorrow"}, id="not a date"),
        # Removing needs an explicit null, so a mistake can't remove it by accident.
        pytest.param({}, id="missing"),
    ],
)
def test_rejects_an_invalid_due_date_when_setting(
    client: TestClient, body: dict[str, str]
) -> None:
    todo_id = create(client, "Buy presents", "2026-12-24")

    response = client.put(f"/todos/{todo_id}/due-date", json=body)

    assert response.status_code == 422
    assert client.get(f"/todos/{todo_id}").json()["due_date"] == "2026-12-24"


def test_returns_404_when_the_todo_does_not_exist(client: TestClient) -> None:
    response = client.put(f"/todos/{uuid4()}/due-date", json={"due_date": "2026-12-24"})

    assert response.status_code == 404
    assert response.json() == {"detail": "Todo not found"}


# Filtering. The client sends its own "today", because the server doesn't know
# which time zone the person is in.


@pytest.fixture
def december(client: TestClient, logged_in: None) -> None:
    """Todos with different due dates. Needs logged_in, so it runs after the login."""
    create(client, "No due date")
    create(client, "Christmas Eve", "2026-12-24")
    create(client, "Yesterday", "2026-12-17")
    create(client, "Today", "2026-12-18")
    create(client, "Last week", "2026-12-11")


@pytest.mark.usefixtures("december")
def test_lists_todos_due_on_a_day(client: TestClient) -> None:
    assert names(client, due_on="2026-12-18") == ["Today"]


@pytest.mark.usefixtures("december")
def test_lists_todos_due_before_a_day_in_their_usual_order(client: TestClient) -> None:
    # Strictly before, so todos due on that day aren't overdue yet.
    assert names(client, due_before="2026-12-18") == ["Yesterday", "Last week"]


@pytest.mark.usefixtures("december")
def test_filters_can_be_combined(client: TestClient) -> None:
    [yesterday] = [t for t in client.get("/todos").json() if t["name"] == "Yesterday"]
    client.put(f"/todos/{yesterday['id']}/done", json={"done": True})

    assert names(client, due_before="2026-12-18", done="false") == ["Last week"]


@pytest.mark.usefixtures("december")
def test_filtering_keeps_the_positions(client: TestClient) -> None:
    todos = client.get("/todos", params={"due_on": "2026-12-24"}).json()

    assert [(todo["name"], todo["position"]) for todo in todos] == [
        ("Christmas Eve", 2)
    ]


@pytest.mark.parametrize("name", ["due_on", "due_before"])
def test_rejects_a_filter_that_is_not_a_date(client: TestClient, name: str) -> None:
    response = client.get("/todos", params={name: "today"})

    assert response.status_code == 422
