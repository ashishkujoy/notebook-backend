import pytest
from fastapi.testclient import TestClient

from app.dependencies import get_id_generator, get_project_store
from app.main import app
from app.store.id_generator import IdGenerator
from app.store.project_store import InMemoryProjectStore


class FixedIdGenerator(IdGenerator):
    def __init__(self, fixed_id: str = "fixed-id") -> None:
        self._id = fixed_id

    def generate(self) -> str:
        return self._id


@pytest.fixture
def client():
    fixed_id_gen = FixedIdGenerator()
    fresh_store = InMemoryProjectStore(fixed_id_gen)
    app.dependency_overrides[get_project_store] = lambda: fresh_store
    app.dependency_overrides[get_id_generator] = lambda: fixed_id_gen
    yield TestClient(app)
    app.dependency_overrides.clear()


def test_create_project_returns_201_with_project(client):
    response = client.post(
        "/api/projects/create",
        json={"title": "My Project", "description": "A test project"},
    )

    assert response.status_code == 201
    body = response.json()
    assert body["id"] == "fixed-id"
    assert body["title"] == "My Project"
    assert body["description"] == "A test project"


def test_create_project_missing_title_returns_422(client):
    response = client.post(
        "/api/projects/create",
        json={"description": "A test project"},
    )

    assert response.status_code == 422


def test_create_project_missing_description_returns_422(client):
    response = client.post(
        "/api/projects/create",
        json={"title": "My Project"},
    )

    assert response.status_code == 422


def test_create_project_blank_title_returns_422(client):
    response = client.post(
        "/api/projects/create",
        json={"title": "   ", "description": "A test project"},
    )

    assert response.status_code == 422


def test_create_project_blank_description_returns_422(client):
    response = client.post(
        "/api/projects/create",
        json={"title": "My Project", "description": ""},
    )

    assert response.status_code == 422
