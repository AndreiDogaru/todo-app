# Todo App

A small todo API for learning Python and FastAPI using domain-driven design.

## Run it

You need [uv](https://docs.astral.sh/uv/).

```bash
uv sync
uv run alembic upgrade head
uv run fastapi dev
```

Then open http://127.0.0.1:8000/docs to see and try the routes. Todos are saved in `todos.db`, a SQLite file. The `alembic` command creates it, and updates its tables when they change.

## Check it

```bash
uv run ruff check
uv run ruff format
uv run pyright
uv run pytest
```

GitHub runs the same checks on every pull request and every push to `main`.
