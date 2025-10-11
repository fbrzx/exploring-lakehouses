# Customer Profile Feature Specification

## Purpose
Collect comprehensive customer profiles for an e-commerce registration flow, including marketing preferences, security settings, and loyalty metadata.

---

## Domain Model
- `Customer`
  - Core identity: `id`, `email`, `first_name`, `last_name`, `phone_number`
  - Preferences: `marketing_preferences`, `preferred_language`, `newsletter_opt_in`, `allow_third_party_offers`
  - Security: `account_security` (password strength, MFA state, recovery email, backup codes), optional `security_questions`
  - Addresses: array of labeled addresses (shipping/billing/other) with ISO country codes
  - Loyalty: `loyalty_tier` (bronze/silver/gold/platinum), `tags`, `referred_by`
  - Compliance: `accepted_terms`, `terms_version`, `metadata` (key/value)
  - Lifecycle: `status` (pending/active/suspended/closed), timestamps (`created_at`, `updated_at`, `verified_at`)

Shared JSON Schema: `schemas/customer.schema.json`

---

## API Contract (REST)
| Method | Path | Description |
|--------|------|-------------|
| `GET`  | `/customers` | List customers (Spark-backed) |
| `POST` | `/customers` | Create customer |
| `GET`  | `/customers/{id}` | Retrieve a customer |
| `PUT`  | `/customers/{id}` | Partial update of customer |
| `DELETE` | `/customers/{id}` | Delete customer (204) |
| `GET` | `/schemas/customer` | Publish JSON schema |

Validation relies on `CustomerCreate`/`CustomerUpdate` Pydantic models generated from the schema. Storage backend defaults to Spark unless `CUSTOMER_STORAGE_BACKEND=memory`.

---

## GraphQL Contract
Custom Strawberry schema with explicit enums and nested types:
- `Query.customers`: `[Customer!]!`
- `Query.customer(id: String!): Customer`
- `Mutation.createCustomer(input: CustomerCreateInput!): Customer!`
- `Mutation.updateCustomer(id: String!, input: CustomerUpdateInput!): Customer!`
- `Mutation.deleteCustomer(id: String!): Boolean!`

`CustomerCreateInput` requires at least one address and explicit `acceptedTerms=true`. Metadata is represented as a list of key/value pairs for compatibility with Strawberry.

---

## Storage Strategy
- Default persistence via `SparkCustomerStorage`, writing Parquet (id, payload JSON, timestamps) into `/lakehouse/customers`.
- In-memory storage supports tests and local overrides (`CUSTOMER_STORAGE_BACKEND=memory`).
- Seeder populates synthetic records using the configured backend.

---

## Seeding
- `make seed` ensures Spark master/worker are running and invokes `python -m app.seed` inside the API container with `CUSTOMER_SPARK_MASTER=local[*]`.
- Seeder randomises loyalty tier, status, marketing consents, and tags while validating against the shared schema before persisting.

---

## Testing
- Extended `api/tests/test_api.py` exercises REST CRUD and GraphQL operations against the in-memory backend.
- TODO: add targeted unit tests for metadata conversion helpers and seed generation as feature composition expands.
