# Todo App

A small todo API for learning Python, FastAPI and domain-driven design.

## Run it

You need [uv](https://docs.astral.sh/uv/).

```bash
uv sync
uv run fastapi dev
```

Then open http://127.0.0.1:8000/docs to try the API.

## API

| Method | Path | Body | Returns |
|---|---|---|---|
| `POST` | `/todos` | `{"name": "Learn FastAPI"}` | `201` and the new todo's `id` |

Todos are kept in memory, so they disappear when the app restarts.

## Check it

```bash
uv run ruff check
uv run ruff format
uv run pyright
uv run pytest
```

GitHub runs the same checks on every pull request and every push to `main`.

## Structure

Each layer of `app/todos/` has its own file:

- `domain.py`: what a todo is
- `application.py`: what you can do with todos
- `infrastructure.py`: how todos are stored
- `api.py`: the HTTP routes
