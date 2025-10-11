from datetime import datetime
from typing import Iterator, Optional, Tuple

import pytest
from fastapi.testclient import TestClient
from jsonschema import Draft7Validator

from app.main import (
    app,
    get_customer_storage,
    get_customer_validator,
    get_in_memory_customer_storage,
    get_in_memory_todo_storage,
    get_todo_storage,
    get_todo_validator,
    load_customer_schema,
    load_todo_schema,
)
from app.models import Customer, Todo
from app.storage import InMemoryCustomerStorage, InMemoryTodoStorage


# ------------------------------------------------------------------------------
# Fixtures


@pytest.fixture
def client_with_backends() -> Iterator[Tuple[TestClient, InMemoryTodoStorage, InMemoryCustomerStorage]]:
    todo_storage = get_in_memory_todo_storage()
    customer_storage = get_in_memory_customer_storage()

    app.dependency_overrides[get_todo_storage] = lambda: todo_storage
    app.dependency_overrides[get_customer_storage] = lambda: customer_storage
    app.dependency_overrides[get_todo_validator] = lambda: Draft7Validator(load_todo_schema())
    app.dependency_overrides[get_customer_validator] = lambda: Draft7Validator(load_customer_schema())

    client = TestClient(app)
    try:
        yield client, todo_storage, customer_storage
    finally:
        client.close()
        app.dependency_overrides.clear()


def _graphql(client: TestClient, query: str, variables: Optional[dict] = None) -> dict:
    response = client.post("/graphql", json={"query": query, "variables": variables})
    assert response.status_code == 200
    payload = response.json()
    assert "errors" not in payload
    return payload["data"]


# ------------------------------------------------------------------------------
# TODO helpers and tests


def _todo_fixture() -> Todo:
    return Todo(
        id="todo-1",
        title="Seeded",
        completed=False,
        created_at=datetime(2024, 1, 1, 0, 0, 0),
        updated_at=None,
    )


def test_rest_todo_lifecycle(
    client_with_backends: Tuple[TestClient, InMemoryTodoStorage, InMemoryCustomerStorage]
) -> None:
    client, todo_storage, _ = client_with_backends

    todo_storage.load([_todo_fixture()])

    list_response = client.get("/todos")
    assert list_response.status_code == 200
    assert list_response.json()[0]["title"] == "Seeded"

    create_response = client.post("/todos", json={"title": "New"})
    assert create_response.status_code == 201
    created = create_response.json()
    todo_id = created["id"]
    assert created["completed"] is False

    get_response = client.get(f"/todos/{todo_id}")
    assert get_response.status_code == 200

    update_response = client.put(f"/todos/{todo_id}", json={"completed": True})
    assert update_response.status_code == 200
    assert update_response.json()["completed"] is True

    delete_response = client.delete(f"/todos/{todo_id}")
    assert delete_response.status_code == 204


def test_graphql_todo_flow(
    client_with_backends: Tuple[TestClient, InMemoryTodoStorage, InMemoryCustomerStorage]
) -> None:
    client, todo_storage, _ = client_with_backends

    todo_storage.load([_todo_fixture()])

    query = """
    query {
        todos {
            id
            title
            completed
        }
    }
    """
    data = _graphql(client, query)
    assert data["todos"][0]["title"] == "Seeded"

    mutation = """
    mutation CreateTodo($input: TodoCreateInput!) {
        createTodo(input: $input) {
            id
            title
            completed
        }
    }
    """
    created = _graphql(client, mutation, {"input": {"title": "GraphQL"}})["createTodo"]
    assert created["completed"] is False
    assert todo_storage.get_todo(created["id"]) is not None


# ------------------------------------------------------------------------------
# Customer helpers and tests


def _base_account_security() -> dict:
    return {
        "password_strength_score": 3,
        "mfa_enabled": True,
        "recovery_email": "existing.recovery@example.com",
        "backup_codes": ["ABCD12", "EFGH34", "IJKL56"],
    }


def _base_marketing_preferences() -> dict:
    return {
        "email": True,
        "sms": False,
        "push": False,
        "personalised_ads": False,
        "product_recommendations": True,
    }


def _base_address() -> dict:
    return {
        "label": "shipping",
        "street_line1": "123 Sample Street",
        "street_line2": None,
        "city": "Testville",
        "state": "CA",
        "postal_code": "94016",
        "country": "US",
        "is_default": True,
    }


def _customer_payload() -> dict:
    return {
        "email": "existing@example.com",
        "first_name": "Existing",
        "last_name": "Customer",
        "phone_number": "+15550000000",
        "preferred_language": "en",
        "account_security": _base_account_security(),
        "marketing_preferences": _base_marketing_preferences(),
        "addresses": [_base_address()],
        "loyalty_tier": "silver",
        "tags": ["beta"],
        "referred_by": "ref-123",
        "security_questions": [
            {"question": "What is your favourite brand?", "answer_hint": "Think sneakers"}
        ],
        "newsletter_opt_in": True,
        "allow_third_party_offers": False,
        "accepted_terms": True,
        "terms_version": "2024-01",
        "metadata": {"source": "import"},
        "status": "active",
        "created_at": datetime(2024, 1, 1, 0, 0, 0),
        "updated_at": None,
        "verified_at": None,
    }


def _customer_create_payload() -> dict:
    return {
        "email": "jane.doe@example.com",
        "first_name": "Jane",
        "last_name": "Doe",
        "phone_number": "+15551112222",
        "date_of_birth": "1992-05-14",
        "preferred_language": "en",
        "account_security": {
            "password_strength_score": 4,
            "mfa_enabled": True,
            "recovery_email": "jane.recovery@example.com",
            "backup_codes": ["ZXCV12", "QWER34", "TYUI56"],
        },
        "marketing_preferences": _base_marketing_preferences(),
        "addresses": [_base_address() | {"street_line1": "45 Market Road"}],
        "loyalty_tier": "bronze",
        "tags": ["new", "referral"],
        "newsletter_opt_in": True,
        "allow_third_party_offers": False,
        "accepted_terms": True,
        "terms_version": "2024-01",
        "metadata": {"signup_channel": "summer-campaign"},
    }


def test_rest_customer_lifecycle(
    client_with_backends: Tuple[TestClient, InMemoryTodoStorage, InMemoryCustomerStorage]
) -> None:
    client, _, customer_storage = client_with_backends

    customer_storage.load([Customer.model_validate({"id": "cust-1", **_customer_payload()})])

    response = client.get("/customers")
    assert response.status_code == 200
    assert response.json()[0]["status"] == "active"

    create_response = client.post("/customers", json=_customer_create_payload())
    assert create_response.status_code == 201
    created = create_response.json()
    customer_id = created["id"]
    assert created["status"] == "pending"

    _ = client.get(f"/customers/{customer_id}")

    update_response = client.put(
        f"/customers/{customer_id}",
        json={"status": "suspended", "metadata": {"note": "flagged"}},
    )
    assert update_response.status_code == 200
    assert update_response.json()["status"] == "suspended"

    delete_response = client.delete(f"/customers/{customer_id}")
    assert delete_response.status_code == 204


def test_graphql_customer_flow(
    client_with_backends: Tuple[TestClient, InMemoryTodoStorage, InMemoryCustomerStorage]
) -> None:
    client, _, customer_storage = client_with_backends

    customer_storage.load([Customer.model_validate({"id": "cust-2", **_customer_payload()})])

    query = """
    query {
        customers {
            id
            email
            loyaltyTier
        }
    }
    """
    data = _graphql(client, query)
    assert data["customers"][0]["loyaltyTier"] == "silver"

    mutation = """
    mutation CreateCustomer($input: CustomerCreateInput!) {
        createCustomer(input: $input) {
            id
            email
            status
        }
    }
    """
    variables = {
        "input": {
            "email": "graphql@example.com",
            "firstName": "GraphQL",
            "lastName": "User",
            "phoneNumber": "+15553334444",
            "preferredLanguage": "en",
            "acceptedTerms": True,
            "termsVersion": "2024-01",
            "accountSecurity": {
                "passwordStrengthScore": 4,
                "mfaEnabled": True,
                "recoveryEmail": "graphql.recovery@example.com",
                "backupCodes": ["MNOP12", "QRST34", "UVWX56"],
            },
            "marketingPreferences": {
                "email": True,
                "sms": False,
                "push": False,
                "personalisedAds": False,
                "productRecommendations": True,
            },
            "addresses": [
                {
                    "label": "shipping",
                    "streetLine1": "77 Graph Way",
                    "streetLine2": None,
                    "city": "Querytown",
                    "state": "WA",
                    "postalCode": "98101",
                    "country": "US",
                    "isDefault": True,
                }
            ],
            "loyaltyTier": "bronze",
            "newsletterOptIn": True,
            "allowThirdPartyOffers": False,
            "metadata": [{"key": "origin", "value": "graphql"}],
        }
    }

    created = _graphql(client, mutation, variables)["createCustomer"]
    assert created["status"] == "pending"
    assert customer_storage.get_customer(created["id"]) is not None

    update_mutation = """
    mutation UpdateCustomer($id: String!, $input: CustomerUpdateInput!) {
        updateCustomer(id: $id, input: $input) {
            id
            status
            updatedAt
        }
    }
    """
    updated = _graphql(
        client,
        update_mutation,
        {"id": created["id"], "input": {"status": "closed"}},
    )["updateCustomer"]
    assert updated["status"] == "closed"
    assert updated["updatedAt"] is not None
