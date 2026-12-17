# Todo App

A project for learning Python and FastAPI. Keep changes small, and explain new Python or FastAPI concepts when you introduce them.

## Workflow

Andrei reviews changes locally in the IDE, before they are committed. `main` is protected, so every change goes through a pull request.

1. Create a branch from an up-to-date `main` and make the change.
2. Run what CI runs: the commands in `.github/workflows/ci.yml`.
3. Leave the changes uncommitted, summarise them, and wait for Andrei's approval. Edits made after approval need approval again.
4. Once approved, commit, push and open the pull request with `gh pr create`.
5. Turn on auto-merge, which merges when CI is green:
   `gh pr merge --auto --squash`
6. If CI fails, fix it and return to step 3. Once merged, switch to `main`, pull, and delete the local branch.

- Andrei is the sole author of every commit and pull request. Commit with the configured Git identity, and end messages with the description itself, leaving out co-author and "Generated with" lines.

## Code

- Follow the FastAPI guide in `.claude/skills/fastapi`. It is a link into `.venv`, so run `uv sync` first if it is missing.
- Domain-driven design: each feature is a package under `app/` with the same layers as `app/todos/`. `domain.py` imports only the standard library, so storage and HTTP can change without touching it.
- Write the failing test first. Test through the HTTP routes, using the `client` fixture, which gives each test its own empty database.
- After changing a table class, run `uv run alembic revision --autogenerate -m "..."`, then read and correct the generated file: existing rows need values for new columns. Import new table modules in `migrations/env.py`.
- Each request is one transaction, committed in `app/database.py`, so repositories never commit.
- Declare dependency aliases with the `type` keyword (`type TodoRepositoryDep = Annotated[...]`). The guide omits it, but Pylance warns without it.

## README

The README covers only what the project is, how to run it and how to check it. Routes are documented at `/docs` and structure here, so new routes leave the README unchanged.
