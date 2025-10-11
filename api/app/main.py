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
from .models import Customer, CustomerCreate, CustomerUpdate
from .storage import InMemoryCustomerStorage, SparkCustomerStorage


app = FastAPI(title="Lakehouse Customer API")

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
) -> SparkCustomerStorage | InMemoryCustomerStorage:
    active_settings = settings or get_settings()
    if os.environ.get("CUSTOMER_STORAGE_BACKEND", "").lower() == "memory":
        return InMemoryCustomerStorage()
    return SparkCustomerStorage(active_settings.spark_master, active_settings.resolved_data_path)


def get_storage(
    settings: Settings = Depends(get_settings),
) -> SparkCustomerStorage | InMemoryCustomerStorage:
    return resolve_storage_backend(settings)


def load_schema(settings: Settings | None = None) -> Dict[str, Any]:
    active_settings = settings or get_settings()
    return _load_schema(str(active_settings.schema_path))


def get_schema(settings: Settings = Depends(get_settings)) -> Dict[str, Any]:
    return load_schema(settings)


def get_validator(schema: Dict[str, Any] = Depends(get_schema)) -> Draft7Validator:
    return Draft7Validator(schema)


def _resolve_storage_from_request(
    request: Request,
) -> SparkCustomerStorage | InMemoryCustomerStorage:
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


@app.get("/schemas/customer", response_model=Dict[str, Any])
async def customer_schema(schema: Dict[str, Any] = Depends(get_schema)) -> Dict[str, Any]:
    return schema


@app.get("/customers", response_model=List[Customer])
async def list_customers(
    storage: SparkCustomerStorage = Depends(get_storage),
) -> List[Customer]:
    return storage.list_customers()


@app.post("/customers", response_model=Customer, status_code=201)
async def create_customer(
    payload: CustomerCreate,
    storage: SparkCustomerStorage = Depends(get_storage),
    validator: Draft7Validator = Depends(get_validator),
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
    storage: SparkCustomerStorage = Depends(get_storage),
) -> Customer:
    customer = storage.get_customer(customer_id)
    if not customer:
        raise HTTPException(status_code=404, detail="Customer not found")
    return customer


@app.put("/customers/{customer_id}", response_model=Customer)
async def update_customer(
    customer_id: str,
    payload: CustomerUpdate,
    storage: SparkCustomerStorage = Depends(get_storage),
    validator: Draft7Validator = Depends(get_validator),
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
    storage: SparkCustomerStorage = Depends(get_storage),
) -> Response:
    deleted = storage.delete_customer(customer_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Customer not found")
    return Response(status_code=204)


def get_in_memory_storage() -> InMemoryCustomerStorage:
    return InMemoryCustomerStorage()
