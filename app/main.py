from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse

from app.todos.api import router as todos_router
from app.todos.domain import InvalidPositionError, TodoNotFoundError

app = FastAPI(title="Todo App")
app.include_router(todos_router)


@app.exception_handler(TodoNotFoundError)
def handle_todo_not_found(request: Request, error: TodoNotFoundError) -> JSONResponse:
    """Turn a missing todo into a 404, whichever route it happened in."""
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
