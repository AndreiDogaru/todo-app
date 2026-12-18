import pytest
from fastapi.testclient import TestClient

# Any id works, because the login is checked first.
TODO = "/todos/00000000-0000-4000-8000-000000000000"


@pytest.mark.parametrize(
    ("method", "path", "body"),
    [
        ("POST", "/todos", {"name": "Learn FastAPI"}),
        ("GET", "/todos", None),
        ("GET", TODO, None),
        ("PUT", TODO, {"name": "Learn FastAPI"}),
        ("PUT", f"{TODO}/done", {"done": True}),
        ("PUT", f"{TODO}/position", {"position": 1}),
        ("PUT", f"{TODO}/due-date", {"due_date": "2026-12-24"}),
        ("PUT", f"{TODO}/tags", {"tag_ids": []}),
        ("DELETE", TODO, None),
    ],
)
def test_every_todo_route_needs_a_login(
    client: TestClient, method: str, path: str, body: dict[str, object] | None
) -> None:
    response = client.request(method, path, json=body)

    assert response.status_code == 401
    assert response.headers["WWW-Authenticate"] == "Bearer"


def test_every_todo_route_is_in_the_list_above(client: TestClient) -> None:
    """Fails when a todo route is added, as a reminder to add it to the test above."""
    paths = client.get("/openapi.json").json()["paths"]

    routes = {
        (method.upper(), path)
        for path, methods in paths.items()
        if path.startswith("/todos")
        for method in methods
    }

    assert len(routes) == 9
