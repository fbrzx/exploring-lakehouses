from __future__ import annotations

import json
import os
from datetime import datetime
from functools import lru_cache, partial
from pathlib import Path
from typing import Any, Dict, List
from uuid import uuid4

from fastapi import Depends, FastAPI, HTTPException, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from jsonschema import Draft7Validator

from .config import Settings, get_settings
from .graphql import create_graphql_router
from .models import (
    Customer,
    CustomerCreate,
    CustomerUpdate,
    Todo,
    TodoCreate,
    TodoUpdate,
)
from .storage import (
    InMemoryCustomerStorage,
    InMemoryTodoStorage,
    SparkCustomerStorage,
    SparkTodoStorage,
)


app = FastAPI(title="Lakehouse API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=get_settings().allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@lru_cache
def _read_schema(schema_path: Path) -> Dict[str, Any]:
    with open(schema_path, "r", encoding="utf-8") as handle:
        return json.load(handle)


def load_todo_schema(settings: Settings | None = None) -> Dict[str, Any]:
    active = settings or get_settings()
    return _read_schema(active.todo_schema_path)


def load_customer_schema(settings: Settings | None = None) -> Dict[str, Any]:
    active = settings or get_settings()
    return _read_schema(active.customer_schema_path)


def _normalise_backend(value: str | None) -> str:
    return (value or "").strip().lower()


def resolve_todo_storage(settings: Settings | None = None) -> SparkTodoStorage | InMemoryTodoStorage:
    active = settings or get_settings()
    env_override = _normalise_backend(os.environ.get("TODO_STORAGE_BACKEND"))
    backend = env_override or _normalise_backend(active.todo_storage_backend) or "spark"
    if backend == "memory":
        return InMemoryTodoStorage()
    return SparkTodoStorage(active.spark_master, active.resolved_todo_data_path)


def resolve_customer_storage(
    settings: Settings | None = None,
) -> SparkCustomerStorage | InMemoryCustomerStorage:
    active = settings or get_settings()
    env_override = _normalise_backend(os.environ.get("CUSTOMER_STORAGE_BACKEND"))
    backend = env_override or _normalise_backend(active.customer_storage_backend) or "spark"
    if backend == "memory":
        return InMemoryCustomerStorage()
    return SparkCustomerStorage(active.spark_master, active.resolved_customer_data_path)


def get_todo_storage(
    settings: Settings = Depends(get_settings),
) -> SparkTodoStorage | InMemoryTodoStorage:
    return resolve_todo_storage(settings)


def get_customer_storage(
    settings: Settings = Depends(get_settings),
) -> SparkCustomerStorage | InMemoryCustomerStorage:
    return resolve_customer_storage(settings)


def get_todo_schema(settings: Settings = Depends(get_settings)) -> Dict[str, Any]:
    return load_todo_schema(settings)


def get_customer_schema(settings: Settings = Depends(get_settings)) -> Dict[str, Any]:
    return load_customer_schema(settings)


def get_todo_validator(schema: Dict[str, Any] = Depends(get_todo_schema)) -> Draft7Validator:
    return Draft7Validator(schema)


def get_customer_validator(
    schema: Dict[str, Any] = Depends(get_customer_schema),
) -> Draft7Validator:
    return Draft7Validator(schema)


def _resolve_dependency_from_request(
    request: Request, dependency: Any, fallback: Any
) -> Any:
    override = request.app.dependency_overrides.get(dependency)
    if override:
        return override()
    return fallback()


def _resolve_todo_storage_from_request(request: Request) -> SparkTodoStorage | InMemoryTodoStorage:
    return _resolve_dependency_from_request(
        request, get_todo_storage, resolve_todo_storage
    )


def _resolve_customer_storage_from_request(
    request: Request,
) -> SparkCustomerStorage | InMemoryCustomerStorage:
    return _resolve_dependency_from_request(
        request, get_customer_storage, resolve_customer_storage
    )


def _resolve_todo_validator_from_request(
    request: Request, schema: Dict[str, Any]
) -> Draft7Validator:
    return _resolve_dependency_from_request(
        request,
        get_todo_validator,
        lambda: Draft7Validator(schema),
    )


def _resolve_customer_validator_from_request(
    request: Request, schema: Dict[str, Any]
) -> Draft7Validator:
    return _resolve_dependency_from_request(
        request,
        get_customer_validator,
        lambda: Draft7Validator(schema),
    )


_TODO_SCHEMA = load_todo_schema()
_CUSTOMER_SCHEMA = load_customer_schema()

graphql_router = create_graphql_router(
    todo_storage_getter=_resolve_todo_storage_from_request,
    customer_storage_getter=_resolve_customer_storage_from_request,
    todo_validator_getter=partial(_resolve_todo_validator_from_request, schema=_TODO_SCHEMA),
    customer_validator_getter=partial(
        _resolve_customer_validator_from_request, schema=_CUSTOMER_SCHEMA
    ),
)
app.include_router(graphql_router, prefix="/graphql")


# TODO Endpoints -----------------------------------------------------------------


@app.get("/schemas/todo", response_model=Dict[str, Any])
async def todo_schema(schema: Dict[str, Any] = Depends(get_todo_schema)) -> Dict[str, Any]:
    return schema


@app.get("/todos", response_model=List[Todo])
async def list_todos(
    storage: SparkTodoStorage | InMemoryTodoStorage = Depends(get_todo_storage),
) -> List[Todo]:
    return storage.list_todos()


@app.post("/todos", response_model=Todo, status_code=201)
async def create_todo(
    payload: TodoCreate,
    storage: SparkTodoStorage | InMemoryTodoStorage = Depends(get_todo_storage),
    validator: Draft7Validator = Depends(get_todo_validator),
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
    storage: SparkTodoStorage | InMemoryTodoStorage = Depends(get_todo_storage),
) -> Todo:
    todo = storage.get_todo(todo_id)
    if not todo:
        raise HTTPException(status_code=404, detail="Todo not found")
    return todo


@app.put("/todos/{todo_id}", response_model=Todo)
async def update_todo(
    todo_id: str,
    payload: TodoUpdate,
    storage: SparkTodoStorage | InMemoryTodoStorage = Depends(get_todo_storage),
    validator: Draft7Validator = Depends(get_todo_validator),
) -> Todo:
    existing = storage.get_todo(todo_id)
    if not existing:
        raise HTTPException(status_code=404, detail="Todo not found")

    data = existing.model_copy(update=payload.model_dump(exclude_unset=True))
    data.updated_at = datetime.utcnow()
    validator.validate(data.model_dump(mode="json", exclude_none=True))
    storage.upsert_todo(data)
    return data


@app.delete("/todos/{todo_id}", status_code=204, response_class=Response)
async def delete_todo(
    todo_id: str,
    storage: SparkTodoStorage | InMemoryTodoStorage = Depends(get_todo_storage),
) -> Response:
    deleted = storage.delete_todo(todo_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Todo not found")
    return Response(status_code=204)


# Customer Endpoints -------------------------------------------------------------


@app.get("/schemas/customer", response_model=Dict[str, Any])
async def customer_schema(
    schema: Dict[str, Any] = Depends(get_customer_schema),
) -> Dict[str, Any]:
    return schema


@app.get("/customers", response_model=List[Customer])
async def list_customers(
    storage: SparkCustomerStorage | InMemoryCustomerStorage = Depends(get_customer_storage),
) -> List[Customer]:
    return storage.list_customers()


@app.post("/customers", response_model=Customer, status_code=201)
async def create_customer(
    payload: CustomerCreate,
    storage: SparkCustomerStorage | InMemoryCustomerStorage = Depends(get_customer_storage),
    validator: Draft7Validator = Depends(get_customer_validator),
) -> Customer:
    base_payload = payload.model_dump(mode="json", exclude_none=True)
    customer = Customer.model_validate(
        {
            **base_payload,
            "id": str(uuid4()),
            "created_at": datetime.utcnow(),
        }
    )
    validator.validate(customer.model_dump(mode="json", exclude_none=True))
    storage.upsert_customer(customer)
    return customer


@app.get("/customers/{customer_id}", response_model=Customer)
async def get_customer(
    customer_id: str,
    storage: SparkCustomerStorage | InMemoryCustomerStorage = Depends(get_customer_storage),
) -> Customer:
    customer = storage.get_customer(customer_id)
    if not customer:
        raise HTTPException(status_code=404, detail="Customer not found")
    return customer


@app.put("/customers/{customer_id}", response_model=Customer)
async def update_customer(
    customer_id: str,
    payload: CustomerUpdate,
    storage: SparkCustomerStorage | InMemoryCustomerStorage = Depends(get_customer_storage),
    validator: Draft7Validator = Depends(get_customer_validator),
) -> Customer:
    existing = storage.get_customer(customer_id)
    if not existing:
        raise HTTPException(status_code=404, detail="Customer not found")

    updates = payload.model_dump(mode="python", exclude_unset=True)
    updated = existing.model_copy(update=updates)
    updated.updated_at = datetime.utcnow()
    validator.validate(updated.model_dump(mode="json", exclude_none=True))
    storage.upsert_customer(updated)
    return updated


@app.delete("/customers/{customer_id}", status_code=204, response_class=Response)
async def delete_customer(
    customer_id: str,
    storage: SparkCustomerStorage | InMemoryCustomerStorage = Depends(get_customer_storage),
) -> Response:
    deleted = storage.delete_customer(customer_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Customer not found")
    return Response(status_code=204)


# Convenience dependency overrides for tests ------------------------------------


def get_in_memory_todo_storage() -> InMemoryTodoStorage:
    return InMemoryTodoStorage()


def get_in_memory_customer_storage() -> InMemoryCustomerStorage:
    return InMemoryCustomerStorage()
