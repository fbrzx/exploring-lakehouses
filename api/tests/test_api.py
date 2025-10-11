from datetime import datetime
from typing import Iterator, Tuple

import pytest
from fastapi.testclient import TestClient

from app.main import app, get_in_memory_storage, get_storage
from app.models import Customer
from app.storage import InMemoryCustomerStorage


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


def _create_payload() -> dict:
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


@pytest.fixture
def client_with_storage() -> Iterator[Tuple[TestClient, InMemoryCustomerStorage]]:
    storage = get_in_memory_storage()
    app.dependency_overrides[get_storage] = lambda: storage
    client = TestClient(app)
    try:
        yield client, storage
    finally:
        client.close()
        app.dependency_overrides.clear()


def test_list_customers(client_with_storage: Tuple[TestClient, InMemoryCustomerStorage]) -> None:
    client, storage = client_with_storage
    customer = Customer.model_validate({"id": "cust-1", **_customer_payload()})
    storage.load([customer])

    response = client.get("/customers")
    assert response.status_code == 200
    payload = response.json()
    assert payload[0]["email"] == "existing@example.com"
    assert payload[0]["status"] == "active"


def test_create_customer(client_with_storage: Tuple[TestClient, InMemoryCustomerStorage]) -> None:
    client, storage = client_with_storage

    response = client.post("/customers", json=_create_payload())
    assert response.status_code == 201
    data = response.json()
    assert data["email"] == "jane.doe@example.com"
    assert data["status"] == "pending"
    assert storage.get_customer(data["id"]) is not None


def test_update_customer(client_with_storage: Tuple[TestClient, InMemoryCustomerStorage]) -> None:
    client, storage = client_with_storage
    storage.load([Customer.model_validate({"id": "cust-2", **_customer_payload()})])

    response = client.put(
        "/customers/cust-2",
        json={"loyalty_tier": "gold", "status": "suspended", "metadata": {"note": "flagged"}},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["loyalty_tier"] == "gold"
    assert data["status"] == "suspended"
    assert data["metadata"]["note"] == "flagged"


def test_delete_customer(client_with_storage: Tuple[TestClient, InMemoryCustomerStorage]) -> None:
    client, storage = client_with_storage
    storage.load([Customer.model_validate({"id": "cust-3", **_customer_payload()})])

    response = client.delete("/customers/cust-3")
    assert response.status_code == 204
    assert storage.get_customer("cust-3") is None


def test_customer_schema_endpoint(
    client_with_storage: Tuple[TestClient, InMemoryCustomerStorage]
) -> None:
    client, _ = client_with_storage

    response = client.get("/schemas/customer")
    assert response.status_code == 200
    schema = response.json()
    security = schema["properties"]["account_security"]["properties"]
    assert security["password_strength_score"]["maximum"] == 4
    assert "accepted_terms" in schema["properties"]


def test_crud_lifecycle(client_with_storage: Tuple[TestClient, InMemoryCustomerStorage]) -> None:
    client, storage = client_with_storage

    create_payload = _create_payload()
    create_response = client.post("/customers", json=create_payload)
    assert create_response.status_code == 201
    created = create_response.json()
    customer_id = created["id"]

    read_one = client.get(f"/customers/{customer_id}")
    assert read_one.status_code == 200
    assert read_one.json()["email"] == create_payload["email"]

    update = client.put(
        f"/customers/{customer_id}",
        json={"status": "active", "verified_at": "2024-01-15T00:00:00"},
    )
    assert update.status_code == 200
    assert update.json()["status"] == "active"

    listing = client.get("/customers")
    assert listing.status_code == 200
    assert any(customer["id"] == customer_id for customer in listing.json())

    delete = client.delete(f"/customers/{customer_id}")
    assert delete.status_code == 204

    after_delete = client.get("/customers")
    assert after_delete.status_code == 200
    assert not any(customer["id"] == customer_id for customer in after_delete.json())

    missing = client.get(f"/customers/{customer_id}")
    assert missing.status_code == 404

    # Ensure storage emptied
    assert storage.list_customers() == []


def _graphql(client: TestClient, query: str, variables: dict | None = None) -> dict:
    response = client.post("/graphql", json={"query": query, "variables": variables})
    assert response.status_code == 200
    payload = response.json()
    assert "errors" not in payload
    return payload["data"]


def test_graphql_customer_listing(
    client_with_storage: Tuple[TestClient, InMemoryCustomerStorage]
) -> None:
    client, storage = client_with_storage
    storage.load([Customer.model_validate({"id": "cust-4", **_customer_payload()})])

    data = _graphql(client, "{ customers { id email loyaltyTier } }")
    customers = data["customers"]
    assert len(customers) == 1
    assert customers[0]["email"] == "existing@example.com"
    assert customers[0]["loyaltyTier"] == "silver"


def test_graphql_create_customer(
    client_with_storage: Tuple[TestClient, InMemoryCustomerStorage]
) -> None:
    client, storage = client_with_storage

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
            "metadata": {"origin": "graphql"},
        }
    }

    data = _graphql(client, mutation, variables)
    created = data["createCustomer"]
    assert created["email"] == "graphql@example.com"
    assert created["status"] == "pending"
    assert storage.get_customer(created["id"]) is not None


def test_graphql_update_customer(
    client_with_storage: Tuple[TestClient, InMemoryCustomerStorage]
) -> None:
    client, storage = client_with_storage
    storage.load([Customer.model_validate({"id": "cust-5", **_customer_payload()})])

    mutation = """
    mutation UpdateCustomer($id: String!, $input: CustomerUpdateInput!) {
        updateCustomer(id: $id, input: $input) {
            id
            status
            updatedAt
        }
    }
    """
    variables = {"id": "cust-5", "input": {"status": "closed"}}

    data = _graphql(client, mutation, variables)
    updated = data["updateCustomer"]
    assert updated["status"] == "closed"
    assert updated["updatedAt"] is not None
