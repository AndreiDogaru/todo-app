from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse

from app.auth.api import invalid_token_response
from app.auth.api import router as auth_router
from app.auth.domain import (
    EmailAlreadyRegisteredError,
    IncorrectCredentialsError,
    InvalidTokenError,
)
from app.tags.api import router as tags_router
from app.tags.domain import TagAlreadyExistsError, TagNotFoundError
from app.todos.api import router as todos_router
from app.todos.domain import InvalidPositionError, TodoNotFoundError

app = FastAPI(title="Todo App")
app.include_router(todos_router)
app.include_router(auth_router)
app.include_router(tags_router)


@app.exception_handler(TodoNotFoundError)
def handle_todo_not_found(request: Request, error: TodoNotFoundError) -> JSONResponse:
    """Turn a missing todo, or one that belongs to someone else into a 404, whichever route it happened in."""
    return JSONResponse(
        status_code=status.HTTP_404_NOT_FOUND, content={"detail": "Todo not found"}
    )


@app.exception_handler(InvalidPositionError)
def handle_invalid_position(
    request: Request, error: InvalidPositionError
) -> JSONResponse:
    """Turn a move to a position that doesn't exist into a 422."""
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
        content={"detail": str(error)},
    )


@app.exception_handler(EmailAlreadyRegisteredError)
def handle_email_already_registered(
    request: Request, error: EmailAlreadyRegisteredError
) -> JSONResponse:
    """Turn signing up with a taken email into a 409."""
    return JSONResponse(
        status_code=status.HTTP_409_CONFLICT,
        content={"detail": "Email is already registered"},
    )


@app.exception_handler(IncorrectCredentialsError)
def handle_incorrect_credentials(
    request: Request, error: IncorrectCredentialsError
) -> JSONResponse:
    """Turn a failed login into a 401, without saying which part was wrong."""
    return JSONResponse(
        status_code=status.HTTP_401_UNAUTHORIZED,
        content={"detail": "Incorrect email or password"},
        headers={"WWW-Authenticate": "Bearer"},
    )


@app.exception_handler(InvalidTokenError)
def handle_invalid_token(request: Request, error: InvalidTokenError) -> JSONResponse:
    """Turn a token we can't accept into a 401."""
    return invalid_token_response()


@app.exception_handler(TagNotFoundError)
def handle_tag_not_found(request: Request, error: TagNotFoundError) -> JSONResponse:
    """Turn a missing tag, or one that belongs to someone else into a 404, whichever route it happened in."""
    return JSONResponse(
        status_code=status.HTTP_404_NOT_FOUND, content={"detail": "Tag not found"}
    )


@app.exception_handler(TagAlreadyExistsError)
def handle_tag_already_exists(
    request: Request, error: TagAlreadyExistsError
) -> JSONResponse:
    """Turn creating a tag with an existing name into a 409."""
    return JSONResponse(
        status_code=status.HTTP_409_CONFLICT,
        content={"detail": "Tag already exists"},
    )
