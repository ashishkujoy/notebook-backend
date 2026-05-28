import pytest
from fastapi.testclient import TestClient

from app.agent_service import InMemoryAgentService
from app.dependencies import get_agent_service, get_chat_store, get_file_store, get_project_store
from app.main import app
from app.store.chat_store import InMemoryChatStore
from app.store.file_store import InMemoryFileStore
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
    project_store = InMemoryProjectStore(id_gen)
    chat_store = InMemoryChatStore(id_gen)
    file_store = InMemoryFileStore(id_gen)
    agent_service = InMemoryAgentService()
    app.dependency_overrides[get_project_store] = lambda: project_store
    app.dependency_overrides[get_chat_store] = lambda: chat_store
    app.dependency_overrides[get_file_store] = lambda: file_store
    app.dependency_overrides[get_agent_service] = lambda: agent_service
    yield TestClient(app)
    app.dependency_overrides.clear()


@pytest.fixture
def project_id(client):
    response = client.post(
        "/api/projects/create",
        json={"title": "Test Project", "description": "For chat tests"},
    )
    return response.json()["id"]


def test_create_chat_returns_201(client, project_id):
    response = client.post(f"/api/projects/{project_id}/chats")

    assert response.status_code == 201
    body = response.json()
    assert "id" in body
    assert body["project_id"] == project_id
    assert body["messages"] == []


def test_create_chat_unknown_project_returns_404(client):
    response = client.post("/api/projects/nonexistent/chats")

    assert response.status_code == 404


def test_get_chat_returns_chat(client, project_id):
    chat_id = client.post(f"/api/projects/{project_id}/chats").json()["id"]

    response = client.get(f"/api/projects/{project_id}/chats/{chat_id}")

    assert response.status_code == 200
    assert response.json()["id"] == chat_id


def test_get_chat_unknown_id_returns_404(client, project_id):
    response = client.get(f"/api/projects/{project_id}/chats/nonexistent")

    assert response.status_code == 404


def test_send_message_appends_user_and_assistant_messages(client, project_id):
    chat_id = client.post(f"/api/projects/{project_id}/chats").json()["id"]

    response = client.post(
        f"/api/projects/{project_id}/chats/{chat_id}/messages",
        json={"content": "hi there"},
    )

    assert response.status_code == 201
    messages = response.json()["messages"]
    assert len(messages) == 2
    assert messages[0] == {"role": "user", "content": "hi there"}
    assert messages[1] == {"role": "assistant", "content": "test response"}


def test_send_message_unknown_chat_returns_404(client, project_id):
    response = client.post(
        f"/api/projects/{project_id}/chats/nonexistent/messages",
        json={"content": "hi"},
    )

    assert response.status_code == 404


def test_send_multiple_messages_accumulates_history(client, project_id):
    chat_id = client.post(f"/api/projects/{project_id}/chats").json()["id"]

    client.post(
        f"/api/projects/{project_id}/chats/{chat_id}/messages",
        json={"content": "first"},
    )
    response = client.post(
        f"/api/projects/{project_id}/chats/{chat_id}/messages",
        json={"content": "second"},
    )

    messages = response.json()["messages"]
    assert len(messages) == 4
    assert messages[0]["content"] == "first"
    assert messages[2]["content"] == "second"
