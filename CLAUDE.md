# Todo App

A project for learning Python and FastAPI. Keep changes small, and explain new Python or FastAPI concepts when you introduce them.

## Workflow

- Every change reaches `main` through a pull request: branch, push, `gh pr create`. Andrei decides when to merge.
- Before pushing, run what CI runs: the commands in `.github/workflows/ci.yml`.
- Squash-merge, so each pull request becomes one commit on `main`.
- Andrei is the sole author of every commit and pull request. Commit with the configured Git identity, and end messages with the description itself, leaving out co-author and "Generated with" lines.

## Code

- Follow the FastAPI guide in `.claude/skills/fastapi`. It is a link into `.venv`, so run `uv sync` first if it is missing.
- Domain-driven design: each feature is a package under `app/` with the same layers as `app/todos/`. `domain.py` imports only the standard library, so storage and HTTP can change without touching it.
- Write the failing test first. Test through the HTTP routes, with an empty repository swapped in through `app.dependency_overrides`.
- Declare dependency aliases with the `type` keyword (`type TodoRepositoryDep = Annotated[...]`). The guide omits it, but Pylance warns without it.

## README

The README covers only what the project is, how to run it and how to check it. Routes are documented at `/docs` and structure here, so new routes leave the README unchanged.
