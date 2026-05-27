import pytest
from fastapi.testclient import TestClient

from app.dependencies import get_id_generator, get_project_store
from app.main import app
from app.store.id_generator import IdGenerator
from app.store.project_store import InMemoryProjectStore


class SequentialIdGenerator(IdGenerator):
    def __init__(self) -> None:
        self._counter = 0

    def generate(self) -> str:
        self._counter += 1
        return f"id-{self._counter}"


@pytest.fixture
def client():
    id_gen = SequentialIdGenerator()
    fresh_store = InMemoryProjectStore(id_gen)
    app.dependency_overrides[get_project_store] = lambda: fresh_store
    app.dependency_overrides[get_id_generator] = lambda: id_gen
    yield TestClient(app)
    app.dependency_overrides.clear()


@pytest.fixture
def project_id(client):
    response = client.post(
        "/api/projects/create",
        json={"title": "My Project", "description": "A test project"},
    )
    return response.json()["id"]


def test_add_prompt_returns_201_with_updated_project(client, project_id):
    response = client.post(
        f"/api/projects/{project_id}/prompts",
        json={"name": "Summarize", "content": "Summarize the following text:"},
    )

    assert response.status_code == 201
    body = response.json()
    assert len(body["prompts"]) == 1
    prompt = body["prompts"][0]
    assert prompt["name"] == "Summarize"
    assert prompt["content"] == "Summarize the following text:"
    assert "prompt_id" in prompt


def test_add_multiple_prompts(client, project_id):
    client.post(
        f"/api/projects/{project_id}/prompts",
        json={"name": "Summarize", "content": "Summarize this:"},
    )
    response = client.post(
        f"/api/projects/{project_id}/prompts",
        json={"name": "Translate", "content": "Translate to French:"},
    )

    assert response.status_code == 201
    assert len(response.json()["prompts"]) == 2


def test_add_prompt_to_nonexistent_project_returns_404(client):
    response = client.post(
        "/api/projects/nonexistent/prompts",
        json={"name": "Summarize", "content": "Summarize this:"},
    )

    assert response.status_code == 404


def test_add_prompt_blank_name_returns_422(client, project_id):
    response = client.post(
        f"/api/projects/{project_id}/prompts",
        json={"name": "   ", "content": "Summarize this:"},
    )

    assert response.status_code == 422


def test_add_prompt_blank_content_returns_422(client, project_id):
    response = client.post(
        f"/api/projects/{project_id}/prompts",
        json={"name": "Summarize", "content": ""},
    )

    assert response.status_code == 422


def test_add_prompt_missing_name_returns_422(client, project_id):
    response = client.post(
        f"/api/projects/{project_id}/prompts",
        json={"content": "Summarize this:"},
    )

    assert response.status_code == 422
