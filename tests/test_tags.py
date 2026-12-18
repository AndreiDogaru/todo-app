import pytest
from fastapi.testclient import TestClient

# client is logged in as one person, and other_user is someone else.
pytestmark = pytest.mark.usefixtures("logged_in")

# Any id works where only the login is checked.
TAG = "/tags/00000000-0000-4000-8000-000000000000"


def create(client: TestClient, name: str, headers: dict[str, str] | None = None) -> str:
    response = client.post("/tags", json={"name": name}, headers=headers)
    assert response.status_code == 201
    return response.json()["id"]


def names(client: TestClient, headers: dict[str, str] | None = None) -> list[str]:
    return [tag["name"] for tag in client.get("/tags", headers=headers).json()]


# Creating


def test_creates_a_tag(client: TestClient) -> None:
    tag_id = create(client, "work")

    assert client.get("/tags").json() == [{"id": tag_id, "name": "work"}]


def test_trims_the_name(client: TestClient) -> None:
    create(client, "  work  ")

    assert names(client) == ["work"]


@pytest.mark.parametrize(
    "name",
    ["", "   ", "x" * 51],
    ids=["empty", "only spaces", "too long"],
)
def test_rejects_an_invalid_name(client: TestClient, name: str) -> None:
    response = client.post("/tags", json={"name": name})

    assert response.status_code == 422
    assert names(client) == []


def test_accepts_a_name_of_50_characters(client: TestClient) -> None:
    create(client, "x" * 50)

    assert names(client) == ["x" * 50]


@pytest.mark.parametrize("name", ["work", "Work", " WORK "])
def test_rejects_a_name_you_already_use_ignoring_case(
    client: TestClient, name: str
) -> None:
    create(client, "work")

    response = client.post("/tags", json={"name": name})

    assert response.status_code == 409
    assert response.json() == {"detail": "Tag already exists"}
    assert names(client) == ["work"]


def test_two_people_can_use_the_same_name(
    client: TestClient, other_user: dict[str, str]
) -> None:
    create(client, "work")

    create(client, "work", other_user)

    assert names(client) == ["work"]
    assert names(client, other_user) == ["work"]


# Listing


def test_lists_nothing_before_any_tag_is_created(client: TestClient) -> None:
    assert client.get("/tags").json() == []


def test_lists_tags_alphabetically_ignoring_case(client: TestClient) -> None:
    for name in ["work", "Home", "errands", "Garden"]:
        create(client, name)

    assert names(client) == ["errands", "Garden", "Home", "work"]


def test_lists_only_your_own_tags(
    client: TestClient, other_user: dict[str, str]
) -> None:
    create(client, "mine")
    create(client, "theirs", other_user)

    assert names(client) == ["mine"]
    assert names(client, other_user) == ["theirs"]


# Renaming


def test_renames_a_tag(client: TestClient) -> None:
    tag_id = create(client, "wrok")

    response = client.put(f"/tags/{tag_id}", json={"name": "work"})

    assert response.status_code == 200
    assert response.json() == {"id": tag_id, "name": "work"}
    assert client.get("/tags").json() == [{"id": tag_id, "name": "work"}]


def test_renaming_trims_the_name(client: TestClient) -> None:
    tag_id = create(client, "wrok")

    client.put(f"/tags/{tag_id}", json={"name": "  work  "})

    assert names(client) == ["work"]


def test_can_change_only_the_case_of_a_name(client: TestClient) -> None:
    tag_id = create(client, "work")

    response = client.put(f"/tags/{tag_id}", json={"name": "Work"})

    assert response.status_code == 200
    assert names(client) == ["Work"]


def test_rejects_renaming_to_another_tags_name(client: TestClient) -> None:
    create(client, "work")
    home = create(client, "home")

    response = client.put(f"/tags/{home}", json={"name": "WORK"})

    assert response.status_code == 409
    assert response.json() == {"detail": "Tag already exists"}
    assert names(client) == ["home", "work"]


@pytest.mark.parametrize(
    "name",
    ["", "   ", "x" * 51],
    ids=["empty", "only spaces", "too long"],
)
def test_rejects_renaming_to_an_invalid_name(client: TestClient, name: str) -> None:
    tag_id = create(client, "work")

    response = client.put(f"/tags/{tag_id}", json={"name": name})

    assert response.status_code == 422
    assert names(client) == ["work"]


# Deleting


def test_deletes_a_tag(client: TestClient) -> None:
    tag_id = create(client, "work")
    create(client, "home")

    response = client.delete(f"/tags/{tag_id}")

    assert response.status_code == 204
    assert names(client) == ["home"]


def test_a_deleted_name_can_be_used_again(client: TestClient) -> None:
    client.delete(f"/tags/{create(client, 'work')}")

    create(client, "work")

    assert names(client) == ["work"]


# Missing tags and other people's tags


@pytest.mark.parametrize(
    ("method", "body"),
    [("PUT", {"name": "changed"}), ("DELETE", None)],
)
def test_returns_404_when_the_tag_does_not_exist(
    client: TestClient, method: str, body: dict[str, object] | None
) -> None:
    response = client.request(method, TAG, json=body)

    assert response.status_code == 404
    assert response.json() == {"detail": "Tag not found"}


@pytest.mark.parametrize(
    ("method", "body"),
    [("PUT", {"name": "changed"}), ("DELETE", None)],
)
def test_someone_elses_tag_looks_like_it_does_not_exist(
    client: TestClient,
    other_user: dict[str, str],
    method: str,
    body: dict[str, object] | None,
) -> None:
    tag_id = create(client, "mine")

    response = client.request(method, f"/tags/{tag_id}", json=body, headers=other_user)

    assert response.status_code == 404
    assert response.json() == {"detail": "Tag not found"}
    assert names(client) == ["mine"]


# Logging in


@pytest.mark.parametrize(
    ("method", "path", "body"),
    [
        ("POST", "/tags", {"name": "work"}),
        ("GET", "/tags", None),
        ("PUT", TAG, {"name": "work"}),
        ("DELETE", TAG, None),
    ],
)
def test_every_tag_route_needs_a_login(
    client: TestClient, method: str, path: str, body: dict[str, object] | None
) -> None:
    # Remove the token that the logged_in fixture added.
    del client.headers["Authorization"]

    response = client.request(method, path, json=body)

    assert response.status_code == 401
    assert response.headers["WWW-Authenticate"] == "Bearer"


def test_every_tag_route_is_in_the_list_above(client: TestClient) -> None:
    """Fails when a tag route is added, as a reminder to add it to the test above."""
    paths = client.get("/openapi.json").json()["paths"]

    routes = {
        (method.upper(), path)
        for path, methods in paths.items()
        if path.startswith("/tags")
        for method in methods
    }

    assert len(routes) == 4
