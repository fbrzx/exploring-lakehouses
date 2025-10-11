# TODO Feature Specification

## Purpose
Track simple task items with title, completion state, and timestamps. Serves as the starter feature for exercising the platform’s CRUD, validation, and storage flows.

---

## Domain Model
- `Todo`
  - `id`: string (UUID assigned by API)
  - `title`: non-empty string
  - `completed`: boolean (default `false`)
  - `created_at`: RFC 3339 timestamp
  - `updated_at`: RFC 3339 timestamp or `null`

Shared JSON Schema: `schemas/todo.schema.json`

---

## API Contract (REST)
| Method | Path | Description |
|--------|------|-------------|
| `GET`  | `/todos` | List todos (newest first) |
| `POST` | `/todos` | Create todo |
| `GET`  | `/todos/{id}` | Fetch single todo |
| `PUT`  | `/todos/{id}` | Update title/completed |
| `DELETE` | `/todos/{id}` | Remove todo (204) |
| `GET` | `/schemas/todo` | Publish JSON schema |

Validation derives from the shared schema; FastAPI/Pydantic enforce request payloads with `TodoCreate` and `TodoUpdate` models.

---

## GraphQL Contract
Root fields generated from the schema:
- `Query.todos`: `[Todo!]!`
- `Query.todo(id: String!)`: `Todo`
- `Mutation.createTodo(input: TodoCreateInput!): Todo!`
- `Mutation.updateTodo(id: String!, input: TodoUpdateInput!): Todo!`
- `Mutation.deleteTodo(id: String!): Boolean!`

Inputs exclude server-managed fields (`id`, timestamps) and accept partial updates.

---

## Storage Strategy
- Persisted via Spark Parquet at `/lakehouse/todos`.
- `SparkTodoStorage` handles read/write with overwrite semantics.
- `InMemoryTodoStorage` supports unit tests and lightweight environments.

---

## Testing
- Unit tests cover model validation and storage adapters.
- Integration tests (`api/tests/test_api.py`) assert REST and GraphQL flows using FastAPI’s test client with the in-memory backend.

---

## Seed & Tooling
- Seeder optional (mostly for customer feature); TODO data is typically created through API interactions or fixtures.
- Frontend consumes REST endpoints to display and mutate todo items.
