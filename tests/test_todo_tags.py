from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

# client is logged in as one person, and other_user is someone else.
pytestmark = pytest.mark.usefixtures("logged_in")


def create_todo(client: TestClient, name: str) -> str:
    return client.post("/todos", json={"name": name}).json()["id"]


def create_tag(
    client: TestClient, name: str, headers: dict[str, str] | None = None
) -> str:
    return client.post("/tags", json={"name": name}, headers=headers).json()["id"]


def set_tags(client: TestClient, todo_id: str, *tag_ids: str) -> None:
    response = client.put(f"/todos/{todo_id}/tags", json={"tag_ids": list(tag_ids)})
    assert response.status_code == 200


def tag_names(client: TestClient, todo_id: str) -> list[str]:
    return [tag["name"] for tag in client.get(f"/todos/{todo_id}").json()["tags"]]


def names(client: TestClient, **filters: str) -> list[str]:
    return [todo["name"] for todo in client.get("/todos", params=filters).json()]


# Setting a todo's tags


def test_a_new_todo_has_no_tags(client: TestClient) -> None:
    todo_id = create_todo(client, "Buy milk")

    assert client.get(f"/todos/{todo_id}").json()["tags"] == []


def test_sets_a_todos_tags(client: TestClient) -> None:
    todo_id = create_todo(client, "Buy milk")
    errands = create_tag(client, "errands")

    response = client.put(f"/todos/{todo_id}/tags", json={"tag_ids": [errands]})

    assert response.status_code == 200
    assert response.json()["id"] == todo_id
    assert response.json()["tags"] == [{"id": errands, "name": "errands"}]
    assert client.get(f"/todos/{todo_id}").json()["tags"] == [
        {"id": errands, "name": "errands"}
    ]


def test_lists_a_todos_tags_alphabetically_ignoring_case(client: TestClient) -> None:
    todo_id = create_todo(client, "Fix the fence")
    tag_ids = [create_tag(client, name) for name in ["home", "Garden", "weekend"]]

    set_tags(client, todo_id, *tag_ids)

    assert tag_names(client, todo_id) == ["Garden", "home", "weekend"]


def test_setting_tags_replaces_the_old_ones(client: TestClient) -> None:
    todo_id = create_todo(client, "Buy milk")
    home = create_tag(client, "home")
    errands = create_tag(client, "errands")
    set_tags(client, todo_id, home)

    set_tags(client, todo_id, errands)

    assert tag_names(client, todo_id) == ["errands"]


def test_an_empty_list_removes_every_tag(client: TestClient) -> None:
    todo_id = create_todo(client, "Buy milk")
    set_tags(client, todo_id, create_tag(client, "errands"))

    set_tags(client, todo_id)

    assert tag_names(client, todo_id) == []


def test_a_tag_given_twice_is_added_once(client: TestClient) -> None:
    todo_id = create_todo(client, "Buy milk")
    errands = create_tag(client, "errands")

    set_tags(client, todo_id, errands, errands)

    assert tag_names(client, todo_id) == ["errands"]


def test_setting_tags_keeps_everything_else(client: TestClient) -> None:
    todo_id = create_todo(client, "Buy milk")
    before = client.get(f"/todos/{todo_id}").json()

    set_tags(client, todo_id, create_tag(client, "errands"))

    after = client.get(f"/todos/{todo_id}").json()
    assert {**after, "tags": []} == before


def test_one_tag_can_be_on_many_todos(client: TestClient) -> None:
    milk = create_todo(client, "Buy milk")
    bread = create_todo(client, "Buy bread")
    errands = create_tag(client, "errands")

    set_tags(client, milk, errands)
    set_tags(client, bread, errands)

    assert tag_names(client, milk) == ["errands"]
    assert tag_names(client, bread) == ["errands"]


@pytest.mark.parametrize(
    "body",
    [
        pytest.param({}, id="missing"),
        pytest.param({"tag_ids": ["not-an-id"]}, id="not an id"),
        pytest.param({"tag_ids": "errands"}, id="not a list"),
    ],
)
def test_rejects_an_invalid_body(client: TestClient, body: dict[str, object]) -> None:
    todo_id = create_todo(client, "Buy milk")
    errands = create_tag(client, "errands")
    set_tags(client, todo_id, errands)

    response = client.put(f"/todos/{todo_id}/tags", json=body)

    assert response.status_code == 422
    assert tag_names(client, todo_id) == ["errands"]


def test_returns_404_when_a_tag_does_not_exist(client: TestClient) -> None:
    todo_id = create_todo(client, "Buy milk")
    errands = create_tag(client, "errands")
    set_tags(client, todo_id, errands)

    response = client.put(
        f"/todos/{todo_id}/tags", json={"tag_ids": [errands, str(uuid4())]}
    )

    assert response.status_code == 404
    assert response.json() == {"detail": "Tag not found"}
    assert tag_names(client, todo_id) == ["errands"]


def test_cannot_use_someone_elses_tag(
    client: TestClient, other_user: dict[str, str]
) -> None:
    todo_id = create_todo(client, "Buy milk")
    theirs = create_tag(client, "theirs", other_user)

    response = client.put(f"/todos/{todo_id}/tags", json={"tag_ids": [theirs]})

    assert response.status_code == 404
    assert response.json() == {"detail": "Tag not found"}
    assert tag_names(client, todo_id) == []


def test_returns_404_when_the_todo_does_not_exist(client: TestClient) -> None:
    response = client.put(
        f"/todos/{uuid4()}/tags", json={"tag_ids": [create_tag(client, "errands")]}
    )

    assert response.status_code == 404
    assert response.json() == {"detail": "Todo not found"}


# Changes to tags and todos


def test_renaming_a_tag_renames_it_on_its_todos(client: TestClient) -> None:
    todo_id = create_todo(client, "Buy milk")
    tag_id = create_tag(client, "erands")
    set_tags(client, todo_id, tag_id)

    client.put(f"/tags/{tag_id}", json={"name": "errands"})

    assert tag_names(client, todo_id) == ["errands"]


def test_deleting_a_tag_removes_it_from_its_todos(client: TestClient) -> None:
    todo_id = create_todo(client, "Buy milk")
    errands = create_tag(client, "errands")
    set_tags(client, todo_id, errands, create_tag(client, "home"))

    response = client.delete(f"/tags/{errands}")

    assert response.status_code == 204
    assert tag_names(client, todo_id) == ["home"]


def test_deleting_a_todo_keeps_its_tags(client: TestClient) -> None:
    todo_id = create_todo(client, "Buy milk")
    set_tags(client, todo_id, create_tag(client, "errands"))

    response = client.delete(f"/todos/{todo_id}")

    assert response.status_code == 204
    assert [tag["name"] for tag in client.get("/tags").json()] == ["errands"]


# Listing and filtering


@pytest.fixture
def tagged(client: TestClient, logged_in: None) -> dict[str, str]:
    """Four todos, three of them tagged. Returns the tag ids by name."""
    tags = {name: create_tag(client, name) for name in ["errands", "home"]}
    set_tags(client, create_todo(client, "Buy milk"), tags["errands"])
    create_todo(client, "Call mum")
    set_tags(client, create_todo(client, "Fix the fence"), tags["home"])
    set_tags(client, create_todo(client, "Buy a drill"), tags["errands"], tags["home"])
    return tags


def test_lists_todos_with_their_tags(
    client: TestClient, tagged: dict[str, str]
) -> None:
    todos = client.get("/todos").json()

    assert [
        (todo["name"], [tag["name"] for tag in todo["tags"]]) for todo in todos
    ] == [
        ("Buy milk", ["errands"]),
        ("Call mum", []),
        ("Fix the fence", ["home"]),
        ("Buy a drill", ["errands", "home"]),
    ]


def test_lists_todos_with_a_tag_in_their_usual_order(
    client: TestClient, tagged: dict[str, str]
) -> None:
    assert names(client, tag=tagged["errands"]) == ["Buy milk", "Buy a drill"]
    assert names(client, tag=tagged["home"]) == ["Fix the fence", "Buy a drill"]


def test_a_filtered_todo_still_shows_all_its_tags(
    client: TestClient, tagged: dict[str, str]
) -> None:
    todos = client.get("/todos", params={"tag": tagged["home"]}).json()

    assert [tag["name"] for tag in todos[-1]["tags"]] == ["errands", "home"]


def test_the_tag_filter_combines_with_done(
    client: TestClient, tagged: dict[str, str]
) -> None:
    milk = client.get("/todos").json()[0]["id"]
    client.put(f"/todos/{milk}/done", json={"done": True})

    assert names(client, tag=tagged["errands"], done="false") == ["Buy a drill"]


def test_filtering_by_tag_keeps_the_positions(
    client: TestClient, tagged: dict[str, str]
) -> None:
    todos = client.get("/todos", params={"tag": tagged["home"]}).json()

    assert [(todo["name"], todo["position"]) for todo in todos] == [
        ("Fix the fence", 3),
        ("Buy a drill", 4),
    ]


def test_filtering_by_an_unknown_tag_lists_nothing(
    client: TestClient, tagged: dict[str, str]
) -> None:
    assert names(client, tag=str(uuid4())) == []


def test_rejects_a_tag_filter_that_is_not_an_id(
    client: TestClient, tagged: dict[str, str]
) -> None:
    response = client.get("/todos", params={"tag": "errands"})

    assert response.status_code == 422
