from __future__ import annotations

from dataclasses import asdict, dataclass, field as dataclass_field, fields as dataclass_fields
from dataclasses import make_dataclass
from datetime import datetime
from typing import Any, Callable, Dict, List, Optional, Protocol, Type, Union, get_args, get_origin
from uuid import uuid4

import strawberry
from fastapi import Request
from jsonschema import Draft7Validator
from strawberry.exceptions import GraphQLError
from strawberry.fastapi import GraphQLRouter
from strawberry.types import Info

from .models import Todo


class TodoStorageProtocol(Protocol):
    def list_todos(self) -> List[Todo]:
        ...

    def get_todo(self, todo_id: str) -> Optional[Todo]:
        ...

    def upsert_todo(self, todo: Todo) -> Todo:
        ...

    def delete_todo(self, todo_id: str) -> bool:
        ...


@dataclass
class GraphQLContext:
    storage: TodoStorageProtocol
    validator: Draft7Validator
    schema: Dict[str, Any]


JSON_TYPE_MAPPING: Dict[str, Type[Any]] = {
    "string": str,
    "boolean": bool,
    "integer": int,
    "number": float,
}


def _normalise_name(raw: str, suffix: str) -> str:
    base = "".join(char for char in raw.title() if char.isalnum()) or "Generated"
    return f"{base}{suffix}"


def _python_type_from_schema(schema: Dict[str, Any]) -> Type[Any]:
    type_hint = schema.get("type", "string")
    if isinstance(type_hint, list):
        non_null = [item for item in type_hint if item != "null"]
        if not non_null:
            return type(None)
        base = _python_type_from_schema({**schema, "type": non_null[0]})
        if "null" in type_hint:
            return Optional[base]  # type: ignore[return-value]
        return base
    if type_hint == "array":
        item_schema = schema.get("items", {"type": "string"})
        item_type = _python_type_from_schema(item_schema)
        return List[item_type]  # type: ignore[return-value]
    if type_hint == "object":
        return Dict[str, Any]
    return JSON_TYPE_MAPPING.get(type_hint, str)


def _is_optional(annotation: Type[Any]) -> bool:
    origin = get_origin(annotation)
    if origin is Union:
        return type(None) in get_args(annotation)
    return False


def _ensure_optional(annotation: Type[Any]) -> Type[Any]:
    if _is_optional(annotation):
        return annotation
    return Optional[annotation]  # type: ignore[return-value]


def _build_dataclass_fields(
    schema: Dict[str, Any],
    *,
    exclude: Optional[set[str]] = None,
    partial: bool = False,
) -> List[tuple[str, Type[Any], Any]]:
    properties = schema.get("properties", {})
    required = set(schema.get("required", []))
    exclude = exclude or set()

    ordered_names: List[str] = [
        name
        for name in properties.keys()
        if name in required and name not in exclude
    ] + [name for name in properties.keys() if name not in required and name not in exclude]

    fields_definition: List[tuple[str, Type[Any], Any]] = []

    for name in ordered_names:
        property_schema = properties[name]
        annotation = _python_type_from_schema(property_schema)
        if partial or name not in required:
            annotation = _ensure_optional(annotation)
            default_value = property_schema.get("default", None)
            default = dataclass_field(default=default_value)
        else:
            default = dataclass_field()
        fields_definition.append((name, annotation, default))

    return fields_definition


def _build_type(schema: Dict[str, Any]) -> Type[Any]:
    type_name = _normalise_name(schema.get("title", "Todo"), "Type")
    dataclass_type = make_dataclass(type_name, _build_dataclass_fields(schema), frozen=True)
    return strawberry.type(dataclass_type)


def _build_input_type(
    schema: Dict[str, Any],
    *,
    name: str,
    exclude: Optional[set[str]] = None,
    partial: bool = False,
) -> Type[Any]:
    dataclass_type = make_dataclass(
        name,
        _build_dataclass_fields(schema, exclude=exclude, partial=partial),
    )
    return strawberry.input(dataclass_type)


def _todo_to_graphql(todo: Todo, graphql_type: Type[Any]) -> Any:
    payload = todo.model_dump(mode="json", exclude_none=True)
    kwargs: Dict[str, Any] = {}
    for field in dataclass_fields(graphql_type):
        if field.name in payload:
            kwargs[field.name] = payload[field.name]
    return graphql_type(**kwargs)


def create_graphql_router(
    *,
    schema: Dict[str, Any],
    storage_getter: Callable[[Request], TodoStorageProtocol],
    validator_getter: Callable[[Request], Draft7Validator],
) -> GraphQLRouter:
    graphql_type = _build_type(schema)
    create_input = _build_input_type(
        schema,
        name=_normalise_name(schema.get("title", "Todo"), "CreateInput"),
        exclude={"id", "created_at", "updated_at"},
        partial=True,
    )
    update_input = _build_input_type(
        schema,
        name=_normalise_name(schema.get("title", "Todo"), "UpdateInput"),
        exclude={"id", "created_at", "updated_at"},
        partial=True,
    )

    def _context_getter(request: Request) -> GraphQLContext:
        return GraphQLContext(
            storage=storage_getter(request),
            validator=validator_getter(request),
            schema=schema,
        )

    def _create_payload(input_data: Any) -> Dict[str, Any]:
        data = asdict(input_data)
        if "title" not in data or data["title"] is None:
            raise GraphQLError("Field 'title' is required")
        if data.get("completed") is None:
            data["completed"] = False
        return {key: value for key, value in data.items() if value is not None}

    def _update_payload(input_data: Any) -> Dict[str, Any]:
        data = {key: value for key, value in asdict(input_data).items() if value is not None}
        if not data:
            raise GraphQLError("At least one field must be provided")
        return data

    @strawberry.type
    class Query:
        @strawberry.field
        def todos(self, info: Info[GraphQLContext, Any]) -> List[graphql_type]:  # type: ignore[valid-type]
            storage = info.context.storage
            return [_todo_to_graphql(todo, graphql_type) for todo in storage.list_todos()]

        @strawberry.field
        def todo(self, info: Info[GraphQLContext, Any], id: str) -> Optional[graphql_type]:  # type: ignore[valid-type]
            storage = info.context.storage
            todo = storage.get_todo(id)
            if not todo:
                return None
            return _todo_to_graphql(todo, graphql_type)

    @strawberry.type
    class Mutation:
        @strawberry.mutation
        def create_todo(self, info: Info[GraphQLContext, Any], input: create_input) -> graphql_type:  # type: ignore[valid-type]
            storage = info.context.storage
            validator = info.context.validator

            payload = _create_payload(input)
            todo = Todo(
                id=str(uuid4()),
                title=payload["title"],
                completed=payload.get("completed", False),
                created_at=datetime.utcnow(),
            )
            validator.validate(todo.model_dump(mode="json", exclude_none=True))
            storage.upsert_todo(todo)
            return _todo_to_graphql(todo, graphql_type)

        @strawberry.mutation
        def update_todo(
            self,
            info: Info[GraphQLContext, Any],
            id: str,
            input: update_input,
        ) -> graphql_type:  # type: ignore[valid-type]
            storage = info.context.storage
            validator = info.context.validator

            existing = storage.get_todo(id)
            if not existing:
                raise GraphQLError("Todo not found")

            updates = _update_payload(input)
            updated = existing.model_copy(update=updates)
            updated.updated_at = datetime.utcnow()
            validator.validate(updated.model_dump(mode="json", exclude_none=True))
            storage.upsert_todo(updated)
            return _todo_to_graphql(updated, graphql_type)

        @strawberry.mutation
        def delete_todo(self, info: Info[GraphQLContext, Any], id: str) -> bool:
            storage = info.context.storage
            deleted = storage.delete_todo(id)
            if not deleted:
                raise GraphQLError("Todo not found")
            return True

    schema_definition = strawberry.Schema(query=Query, mutation=Mutation)

    return GraphQLRouter(schema_definition, context_getter=_context_getter)

