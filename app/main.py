from fastapi import FastAPI

from app.todos.api import router as todos_router

app = FastAPI(title="Todo App")
app.include_router(todos_router)
