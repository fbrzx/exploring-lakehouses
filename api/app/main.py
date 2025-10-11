from datetime import datetime
import json
from functools import lru_cache, partial
from pathlib import Path
from typing import Any, Dict, List
from uuid import uuid4

from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from jsonschema import Draft7Validator

from .config import Settings, get_settings
from .models import Todo, TodoCreate, TodoUpdate
from .storage import InMemoryTodoStorage, SparkTodoStorage
import os

from .graphql import create_graphql_router


app = FastAPI(title="Lakehouse TODO API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=get_settings().allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@lru_cache
def _load_schema(schema_path: str) -> Dict[str, Any]:
    with open(Path(schema_path), "r", encoding="utf-8") as handle:
        return json.load(handle)


def resolve_storage_backend(
    settings: Settings | None = None,
) -> SparkTodoStorage | InMemoryTodoStorage:
    active_settings = settings or get_settings()
    if os.environ.get("TODO_STORAGE_BACKEND", "").lower() == "memory":
        return InMemoryTodoStorage()
    return SparkTodoStorage(active_settings.spark_master, active_settings.resolved_data_path)


def get_storage(settings: Settings = Depends(get_settings)) -> SparkTodoStorage | InMemoryTodoStorage:
    return resolve_storage_backend(settings)


def load_schema(settings: Settings | None = None) -> Dict[str, Any]:
    active_settings = settings or get_settings()
    return _load_schema(str(active_settings.schema_path))


def get_schema(settings: Settings = Depends(get_settings)) -> Dict[str, Any]:
    return load_schema(settings)


def get_validator(schema: Dict[str, Any] = Depends(get_schema)) -> Draft7Validator:
    return Draft7Validator(schema)


def _resolve_storage_from_request(request: Request) -> SparkTodoStorage | InMemoryTodoStorage:
    override = request.app.dependency_overrides.get(get_storage)
    if override:
        return override()
    return resolve_storage_backend()


def _resolve_validator_from_request(
    request: Request, schema: Dict[str, Any]
) -> Draft7Validator:
    override = request.app.dependency_overrides.get(get_validator)
    if override:
        return override()
    return Draft7Validator(schema)


_schema_document = load_schema()
graphql_router = create_graphql_router(
    schema=_schema_document,
    storage_getter=_resolve_storage_from_request,
    validator_getter=partial(_resolve_validator_from_request, schema=_schema_document),
)
app.include_router(graphql_router, prefix="/graphql")


@app.get("/schemas/todo", response_model=Dict[str, Any])
async def todo_schema(schema: Dict[str, Any] = Depends(get_schema)) -> Dict[str, Any]:
    return schema


@app.get("/todos", response_model=List[Todo])
async def list_todos(
    storage: SparkTodoStorage = Depends(get_storage),
) -> List[Todo]:
    return storage.list_todos()


@app.post("/todos", response_model=Todo, status_code=201)
async def create_todo(
    payload: TodoCreate,
    storage: SparkTodoStorage = Depends(get_storage),
    validator: Draft7Validator = Depends(get_validator),
) -> Todo:
    todo = Todo(
        id=str(uuid4()),
        title=payload.title,
        completed=payload.completed,
        created_at=datetime.utcnow(),
    )
    validator.validate(todo.model_dump(mode="json", exclude_none=True))
    storage.upsert_todo(todo)
    return todo


@app.get("/todos/{todo_id}", response_model=Todo)
async def get_todo(
    todo_id: str,
    storage: SparkTodoStorage = Depends(get_storage),
) -> Todo:
    todo = storage.get_todo(todo_id)
    if not todo:
        raise HTTPException(status_code=404, detail="Todo not found")
    return todo


@app.put("/todos/{todo_id}", response_model=Todo)
async def update_todo(
    todo_id: str,
    payload: TodoUpdate,
    storage: SparkTodoStorage = Depends(get_storage),
    validator: Draft7Validator = Depends(get_validator),
) -> Todo:
    existing = storage.get_todo(todo_id)
    if not existing:
        raise HTTPException(status_code=404, detail="Todo not found")

    data = existing.model_copy(update=payload.model_dump(exclude_unset=True))
    data.updated_at = datetime.utcnow()
    validator.validate(data.model_dump(mode="json", exclude_none=True))
    storage.upsert_todo(data)
    return data


@app.delete("/todos/{todo_id}", status_code=204)
async def delete_todo(
    todo_id: str,
    storage: SparkTodoStorage = Depends(get_storage),
) -> None:
    deleted = storage.delete_todo(todo_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Todo not found")


# Convenience dependency for testing

def get_in_memory_storage() -> InMemoryTodoStorage:
    return InMemoryTodoStorage()
