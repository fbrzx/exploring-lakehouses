from __future__ import annotations

from dataclasses import dataclass, field, fields, is_dataclass
from datetime import date, datetime
from enum import Enum
from typing import Any, Callable, Dict, List, Optional, Protocol
from uuid import uuid4

import strawberry
from fastapi import Request
from jsonschema import Draft7Validator
from strawberry.exceptions import GraphQLError
from strawberry.fastapi import GraphQLRouter
from strawberry.types import Info

from .models import (
    Customer,
    CustomerCreate,
    CustomerUpdate,
    Todo,
    TodoCreate,
    TodoUpdate,
)


class TodoStorageProtocol(Protocol):
    def list_todos(self) -> List[Todo]:
        ...

    def get_todo(self, todo_id: str) -> Optional[Todo]:
        ...

    def upsert_todo(self, todo: Todo) -> Todo:
        ...

    def delete_todo(self, todo_id: str) -> bool:
        ...


class CustomerStorageProtocol(Protocol):
    def list_customers(self) -> List[Customer]:
        ...

    def get_customer(self, customer_id: str) -> Optional[Customer]:
        ...

    def upsert_customer(self, customer: Customer) -> Customer:
        ...

    def delete_customer(self, customer_id: str) -> bool:
        ...


@dataclass
class GraphQLContext:
    todo_storage: TodoStorageProtocol
    customer_storage: CustomerStorageProtocol
    todo_validator: Draft7Validator
    customer_validator: Draft7Validator


# ------------------------------------------------------------------------------
# TODO types


@strawberry.type
class TodoType:
    id: str
    title: str
    completed: bool
    created_at: datetime
    updated_at: Optional[datetime]


@strawberry.input
class TodoCreateInput:
    title: str
    completed: bool = False


@strawberry.input
class TodoUpdateInput:
    title: Optional[str] = None
    completed: Optional[bool] = None


def _todo_to_graphql(todo: Todo) -> TodoType:
    return TodoType(
        id=todo.id,
        title=todo.title,
        completed=todo.completed,
        created_at=todo.created_at,
        updated_at=todo.updated_at,
    )


def _todo_create_payload(input_data: TodoCreateInput) -> Dict[str, Any]:
    data = {"title": input_data.title, "completed": input_data.completed}
    if not data["title"]:
        raise GraphQLError("Field 'title' is required")
    return data


def _todo_update_payload(input_data: TodoUpdateInput) -> Dict[str, Any]:
    payload: Dict[str, Any] = {}
    if input_data.title is not None:
        if len(input_data.title) == 0:
            raise GraphQLError("Field 'title' must not be empty")
        payload["title"] = input_data.title
    if input_data.completed is not None:
        payload["completed"] = input_data.completed
    if not payload:
        raise GraphQLError("At least one field must be provided")
    return payload


# ------------------------------------------------------------------------------
# Customer types


@strawberry.enum
class AddressLabel(Enum):
    SHIPPING = "shipping"
    BILLING = "billing"
    OTHER = "other"


@strawberry.enum
class LoyaltyTier(Enum):
    BRONZE = "bronze"
    SILVER = "silver"
    GOLD = "gold"
    PLATINUM = "platinum"


@strawberry.enum
class CustomerStatus(Enum):
    PENDING = "pending"
    ACTIVE = "active"
    SUSPENDED = "suspended"
    CLOSED = "closed"


@strawberry.type
class MarketingPreferencesType:
    email: bool
    sms: bool
    push: bool
    personalised_ads: bool
    product_recommendations: bool


@strawberry.input
class MarketingPreferencesInput:
    email: bool = True
    sms: bool = False
    push: bool = False
    personalised_ads: bool = False
    product_recommendations: bool = True


@strawberry.type
class AddressType:
    label: AddressLabel
    street_line1: str
    street_line2: Optional[str]
    city: str
    state: Optional[str]
    postal_code: str
    country: str
    is_default: bool


@strawberry.input
class AddressInput:
    label: AddressLabel = AddressLabel.SHIPPING
    street_line1: str
    street_line2: Optional[str] = None
    city: str
    state: Optional[str] = None
    postal_code: str
    country: str
    is_default: bool = False


@strawberry.type
class SecurityQuestionType:
    question: str
    answer_hint: Optional[str]


@strawberry.input
class SecurityQuestionInput:
    question: str
    answer_hint: Optional[str] = None


@strawberry.type
class AccountSecurityType:
    password_strength_score: int
    mfa_enabled: bool
    recovery_email: Optional[str]
    backup_codes: List[str]


@strawberry.input
class AccountSecurityInput:
    password_strength_score: int
    mfa_enabled: bool = False
    recovery_email: Optional[str] = None
    backup_codes: List[str] = field(default_factory=list)


@strawberry.type
class KeyValueType:
    key: str
    value: Optional[str]


@strawberry.input
class KeyValueInput:
    key: str
    value: Optional[str] = None


@strawberry.type
class CustomerType:
    id: str
    email: str
    first_name: str
    last_name: str
    phone_number: Optional[str]
    date_of_birth: Optional[date]
    preferred_language: str
    account_security: AccountSecurityType
    marketing_preferences: MarketingPreferencesType
    addresses: List[AddressType]
    loyalty_tier: LoyaltyTier
    tags: List[str]
    referred_by: Optional[str]
    security_questions: List[SecurityQuestionType]
    newsletter_opt_in: bool
    allow_third_party_offers: bool
    accepted_terms: bool
    terms_version: str
    metadata: List[KeyValueType]
    status: CustomerStatus
    created_at: datetime
    updated_at: Optional[datetime]
    verified_at: Optional[datetime]


@strawberry.input
class CustomerCreateInput:
    email: str
    first_name: str
    last_name: str
    phone_number: Optional[str] = None
    date_of_birth: Optional[date] = None
    preferred_language: str = "en"
    account_security: AccountSecurityInput
    marketing_preferences: MarketingPreferencesInput = field(
        default_factory=MarketingPreferencesInput
    )
    addresses: List[AddressInput] = field(default_factory=list)
    loyalty_tier: LoyaltyTier = LoyaltyTier.BRONZE
    tags: List[str] = field(default_factory=list)
    referred_by: Optional[str] = None
    security_questions: List[SecurityQuestionInput] = field(default_factory=list)
    newsletter_opt_in: bool = True
    allow_third_party_offers: bool = False
    accepted_terms: bool = True
    terms_version: str = "2024-01"
    metadata: List[KeyValueInput] = field(default_factory=list)


@strawberry.input
class CustomerUpdateInput:
    email: Optional[str] = None
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    phone_number: Optional[str] = None
    date_of_birth: Optional[date] = None
    preferred_language: Optional[str] = None
    account_security: Optional[AccountSecurityInput] = None
    marketing_preferences: Optional[MarketingPreferencesInput] = None
    addresses: Optional[List[AddressInput]] = None
    loyalty_tier: Optional[LoyaltyTier] = None
    tags: Optional[List[str]] = None
    referred_by: Optional[str] = None
    security_questions: Optional[List[SecurityQuestionInput]] = None
    newsletter_opt_in: Optional[bool] = None
    allow_third_party_offers: Optional[bool] = None
    metadata: Optional[List[KeyValueInput]] = None
    status: Optional[CustomerStatus] = None
    verified_at: Optional[datetime] = None
    accepted_terms: Optional[bool] = None
    terms_version: Optional[str] = None


def _convert_dataclass(payload: Any) -> Any:
    if is_dataclass(payload):
        return {
            field_info.name: _convert_dataclass(getattr(payload, field_info.name))
            for field_info in fields(payload)
        }
    if isinstance(payload, Enum):
        return payload.value
    if isinstance(payload, list):
        return [_convert_dataclass(item) for item in payload]
    if isinstance(payload, dict):
        return {key: _convert_dataclass(value) for key, value in payload.items()}
    return payload


def _strip_none(value: Any) -> Any:
    if isinstance(value, dict):
        return {
            key: _strip_none(item)
            for key, item in value.items()
            if item is not None
        }
    if isinstance(value, list):
        processed = [_strip_none(item) for item in value]
        return [item for item in processed if item is not None]
    return value


def _account_security_to_type(data: Dict[str, Any]) -> AccountSecurityType:
    return AccountSecurityType(
        password_strength_score=data["password_strength_score"],
        mfa_enabled=data["mfa_enabled"],
        recovery_email=data.get("recovery_email"),
        backup_codes=list(data.get("backup_codes", [])),
    )


def _marketing_preferences_to_type(data: Dict[str, Any]) -> MarketingPreferencesType:
    return MarketingPreferencesType(
        email=data["email"],
        sms=data["sms"],
        push=data["push"],
        personalised_ads=data["personalised_ads"],
        product_recommendations=data["product_recommendations"],
    )


def _address_to_type(data: Dict[str, Any]) -> AddressType:
    return AddressType(
        label=AddressLabel(data["label"]),
        street_line1=data["street_line1"],
        street_line2=data.get("street_line2"),
        city=data["city"],
        state=data.get("state"),
        postal_code=data["postal_code"],
        country=data["country"],
        is_default=data.get("is_default", False),
    )


def _security_question_to_type(data: Dict[str, Any]) -> SecurityQuestionType:
    return SecurityQuestionType(
        question=data["question"],
        answer_hint=data.get("answer_hint"),
    )


def _metadata_to_type(metadata: Dict[str, Optional[str]]) -> List[KeyValueType]:
    return [KeyValueType(key=key, value=value) for key, value in metadata.items()]


def _customer_to_graphql(customer: Customer) -> CustomerType:
    payload = customer.model_dump(mode="python", exclude_none=False)
    return CustomerType(
        id=payload["id"],
        email=payload["email"],
        first_name=payload["first_name"],
        last_name=payload["last_name"],
        phone_number=payload.get("phone_number"),
        date_of_birth=payload.get("date_of_birth"),
        preferred_language=payload["preferred_language"],
        account_security=_account_security_to_type(payload["account_security"]),
        marketing_preferences=_marketing_preferences_to_type(
            payload["marketing_preferences"]
        ),
        addresses=[_address_to_type(address) for address in payload["addresses"]],
        loyalty_tier=LoyaltyTier(payload["loyalty_tier"]),
        tags=list(payload.get("tags", [])),
        referred_by=payload.get("referred_by"),
        security_questions=[
            _security_question_to_type(question)
            for question in payload.get("security_questions", [])
            if question is not None
        ],
        newsletter_opt_in=payload["newsletter_opt_in"],
        allow_third_party_offers=payload["allow_third_party_offers"],
        accepted_terms=payload["accepted_terms"],
        terms_version=payload["terms_version"],
        metadata=_metadata_to_type(payload.get("metadata") or {}),
        status=CustomerStatus(payload["status"]),
        created_at=payload["created_at"],
        updated_at=payload.get("updated_at"),
        verified_at=payload.get("verified_at"),
    )


def _customer_create_payload(input_data: CustomerCreateInput) -> Dict[str, Any]:
    raw = _convert_dataclass(input_data)
    if not raw.get("addresses"):
        raise GraphQLError("At least one address must be provided")
    metadata_items = raw.get("metadata") or []
    raw["metadata"] = {item["key"]: item.get("value") for item in metadata_items}
    return raw


def _customer_update_payload(input_data: CustomerUpdateInput) -> Dict[str, Any]:
    raw = _convert_dataclass(input_data)
    cleaned = _strip_none(raw)
    if "metadata" in cleaned:
        metadata_items = cleaned.get("metadata") or []
        cleaned["metadata"] = {item["key"]: item.get("value") for item in metadata_items}
    if not cleaned:
        raise GraphQLError("At least one field must be provided")
    return cleaned


def create_graphql_router(
    *,
    todo_storage_getter: Callable[[Request], TodoStorageProtocol],
    customer_storage_getter: Callable[[Request], CustomerStorageProtocol],
    todo_validator_getter: Callable[[Request], Draft7Validator],
    customer_validator_getter: Callable[[Request], Draft7Validator],
) -> GraphQLRouter:
    def _context_getter(request: Request) -> GraphQLContext:
        return GraphQLContext(
            todo_storage=todo_storage_getter(request),
            customer_storage=customer_storage_getter(request),
            todo_validator=todo_validator_getter(request),
            customer_validator=customer_validator_getter(request),
        )

    @strawberry.type
    class Query:
        @strawberry.field
        def todos(self, info: Info[GraphQLContext, Any]) -> List[TodoType]:
            storage = info.context.todo_storage
            return [_todo_to_graphql(todo) for todo in storage.list_todos()]

        @strawberry.field
        def todo(
            self,
            info: Info[GraphQLContext, Any],
            id: str,
        ) -> Optional[TodoType]:
            storage = info.context.todo_storage
            todo_item = storage.get_todo(id)
            if not todo_item:
                return None
            return _todo_to_graphql(todo_item)

        @strawberry.field
        def customers(self, info: Info[GraphQLContext, Any]) -> List[CustomerType]:
            storage = info.context.customer_storage
            return [_customer_to_graphql(customer) for customer in storage.list_customers()]

        @strawberry.field
        def customer(
            self,
            info: Info[GraphQLContext, Any],
            id: str,
        ) -> Optional[CustomerType]:
            storage = info.context.customer_storage
            customer = storage.get_customer(id)
            if not customer:
                return None
            return _customer_to_graphql(customer)

    @strawberry.type
    class Mutation:
        @strawberry.mutation
        def create_todo(
            self,
            info: Info[GraphQLContext, Any],
            input: TodoCreateInput,
        ) -> TodoType:
            storage = info.context.todo_storage
            validator = info.context.todo_validator

            payload = _todo_create_payload(input)
            todo = Todo(
                id=str(uuid4()),
                title=payload["title"],
                completed=payload.get("completed", False),
                created_at=datetime.utcnow(),
            )
            validator.validate(todo.model_dump(mode="json", exclude_none=True))
            storage.upsert_todo(todo)
            return _todo_to_graphql(todo)

        @strawberry.mutation
        def update_todo(
            self,
            info: Info[GraphQLContext, Any],
            id: str,
            input: TodoUpdateInput,
        ) -> TodoType:
            storage = info.context.todo_storage
            validator = info.context.todo_validator

            existing = storage.get_todo(id)
            if not existing:
                raise GraphQLError("Todo not found")

            payload = _todo_update_payload(input)
            updated = existing.model_copy(update=payload)
            updated.updated_at = datetime.utcnow()
            validator.validate(updated.model_dump(mode="json", exclude_none=True))
            storage.upsert_todo(updated)
            return _todo_to_graphql(updated)

        @strawberry.mutation
        def delete_todo(self, info: Info[GraphQLContext, Any], id: str) -> bool:
            storage = info.context.todo_storage
            deleted = storage.delete_todo(id)
            if not deleted:
                raise GraphQLError("Todo not found")
            return True

        @strawberry.mutation
        def create_customer(
            self,
            info: Info[GraphQLContext, Any],
            input: CustomerCreateInput,
        ) -> CustomerType:
            storage = info.context.customer_storage
            validator = info.context.customer_validator

            payload = _customer_create_payload(input)
            validated = CustomerCreate.model_validate(payload)
            now = datetime.utcnow()
            customer = Customer.model_validate(
                {
                    **validated.model_dump(mode="python", exclude_none=True),
                    "id": str(uuid4()),
                    "status": CustomerStatus.PENDING.value,
                    "created_at": now,
                }
            )
            validator.validate(customer.model_dump(mode="json", exclude_none=True))
            storage.upsert_customer(customer)
            return _customer_to_graphql(customer)

        @strawberry.mutation
        def update_customer(
            self,
            info: Info[GraphQLContext, Any],
            id: str,
            input: CustomerUpdateInput,
        ) -> CustomerType:
            storage = info.context.customer_storage
            validator = info.context.customer_validator

            existing = storage.get_customer(id)
            if not existing:
                raise GraphQLError("Customer not found")

            payload = _customer_update_payload(input)
            validated = CustomerUpdate.model_validate(payload)
            updated = existing.model_copy(
                update=validated.model_dump(mode="python", exclude_unset=True)
            )
            updated.updated_at = datetime.utcnow()
            validator.validate(updated.model_dump(mode="json", exclude_none=True))
            storage.upsert_customer(updated)
            return _customer_to_graphql(updated)

        @strawberry.mutation
        def delete_customer(self, info: Info[GraphQLContext, Any], id: str) -> bool:
            storage = info.context.customer_storage
            deleted = storage.delete_customer(id)
            if not deleted:
                raise GraphQLError("Customer not found")
            return True

    schema_definition = strawberry.Schema(query=Query, mutation=Mutation)

    return GraphQLRouter(schema_definition, context_getter=_context_getter)
