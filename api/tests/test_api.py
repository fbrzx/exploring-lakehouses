from datetime import datetime
from typing import Iterator, Tuple

import pytest
from fastapi.testclient import TestClient

from app.main import app, get_in_memory_storage, get_storage
from app.models import Todo
from app.storage import InMemoryTodoStorage


@pytest.fixture
def client_with_storage() -> Iterator[Tuple[TestClient, InMemoryTodoStorage]]:
    storage = get_in_memory_storage()
    app.dependency_overrides[get_storage] = lambda: storage
    client = TestClient(app)
    try:
        yield client, storage
    finally:
        client.close()
        app.dependency_overrides.clear()


def test_list_todos(client_with_storage: Tuple[TestClient, InMemoryTodoStorage]) -> None:
    client, storage = client_with_storage
    storage.load(
        [
            Todo(
                id="1",
                title="Existing",
                completed=False,
                created_at=datetime(2024, 1, 1, 0, 0, 0),
                updated_at=None,
            )
        ]
    )

    response = client.get("/todos")
    assert response.status_code == 200
    assert response.json()[0]["title"] == "Existing"


def test_create_todo(client_with_storage: Tuple[TestClient, InMemoryTodoStorage]) -> None:
    client, _ = client_with_storage

    response = client.post("/todos", json={"title": "New"})
    assert response.status_code == 201
    data = response.json()
    assert data["title"] == "New"
    assert data["completed"] is False


def test_update_todo(client_with_storage: Tuple[TestClient, InMemoryTodoStorage]) -> None:
    client, storage = client_with_storage
    storage.load(
        [
            Todo(
                id="1",
                title="Existing",
                completed=False,
                created_at=datetime(2024, 1, 1, 0, 0, 0),
                updated_at=None,
            )
        ]
    )

    response = client.put("/todos/1", json={"completed": True})
    assert response.status_code == 200
    data = response.json()
    assert data["completed"] is True


def test_delete_todo(client_with_storage: Tuple[TestClient, InMemoryTodoStorage]) -> None:
    client, storage = client_with_storage
    storage.load(
        [
            Todo(
                id="1",
                title="Existing",
                completed=False,
                created_at=datetime(2024, 1, 1, 0, 0, 0),
                updated_at=None,
            )
        ]
    )

    response = client.delete("/todos/1")
    assert response.status_code == 204


def test_todo_schema_endpoint(client_with_storage: Tuple[TestClient, InMemoryTodoStorage]) -> None:
    client, _ = client_with_storage

    response = client.get("/schemas/todo")
    assert response.status_code == 200
    payload = response.json()
    assert payload["properties"]["title"]["minLength"] == 1
    assert "Task title" in payload["properties"]["title"]["title"]


def test_crud_lifecycle(client_with_storage: Tuple[TestClient, InMemoryTodoStorage]) -> None:
    client, _ = client_with_storage

    create = client.post("/todos", json={"title": "Lifecycle"})
    assert create.status_code == 201
    created = create.json()
    todo_id = created["id"]

    read_one = client.get(f"/todos/{todo_id}")
    assert read_one.status_code == 200
    assert read_one.json()["title"] == "Lifecycle"

    update = client.put(f"/todos/{todo_id}", json={"completed": True})
    assert update.status_code == 200
    assert update.json()["completed"] is True

    listing = client.get("/todos")
    assert listing.status_code == 200
    assert any(todo["id"] == todo_id for todo in listing.json())

    delete = client.delete(f"/todos/{todo_id}")
    assert delete.status_code == 204

    after_delete = client.get("/todos")
    assert after_delete.status_code == 200
    assert not any(todo["id"] == todo_id for todo in after_delete.json())

    missing = client.get(f"/todos/{todo_id}")
    assert missing.status_code == 404
