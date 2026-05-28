import json

import pytest
from fastapi.testclient import TestClient

from app.agent_service import InMemoryAgentService
from app.dependencies import get_agent_service, get_chat_store, get_file_store, get_project_store, get_title_service
from app.main import app
from app.store.chat_store import InMemoryChatStore
from app.store.file_store import InMemoryFileStore
from app.store.id_generator import IdGenerator
from app.store.project_store import InMemoryProjectStore
from app.title_service import InMemoryTitleService


def _parse_sse_done_chat(response) -> dict:
    for line in response.text.split("\n"):
        if line.startswith("data: "):
            event = json.loads(line[6:])
            if event.get("type") == "done":
                return event["chat"]
    raise AssertionError(f"No 'done' event in SSE response: {response.text!r}")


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
    title_service = InMemoryTitleService()
    app.dependency_overrides[get_project_store] = lambda: project_store
    app.dependency_overrides[get_chat_store] = lambda: chat_store
    app.dependency_overrides[get_file_store] = lambda: file_store
    app.dependency_overrides[get_agent_service] = lambda: agent_service
    app.dependency_overrides[get_title_service] = lambda: title_service
    yield TestClient(app)
    app.dependency_overrides.clear()


@pytest.fixture
def project_id(client):
    response = client.post(
        "/api/projects/create",
        json={"title": "Test Project", "description": "For chat tests"},
    )
    return response.json()["id"]


def test_list_chats_returns_empty_for_project_with_no_chats(client, project_id):
    response = client.get(f"/api/projects/{project_id}/chats")

    assert response.status_code == 200
    assert response.json() == []


def test_list_chats_unknown_project_returns_404(client):
    response = client.get("/api/projects/nonexistent/chats")

    assert response.status_code == 404


def test_list_chats_returns_summaries_sorted_latest_updated_first(client, project_id):
    chat1_id = client.post(f"/api/projects/{project_id}/chats").json()["id"]
    chat2_id = client.post(f"/api/projects/{project_id}/chats").json()["id"]
    client.post(
        f"/api/projects/{project_id}/chats/{chat1_id}/messages",
        json={"content": "hello"},
    )

    response = client.get(f"/api/projects/{project_id}/chats")

    assert response.status_code == 200
    summaries = response.json()
    assert len(summaries) == 2
    assert summaries[0]["id"] == chat1_id
    assert summaries[1]["id"] == chat2_id
    assert "title" in summaries[0]
    assert "updated_at" in summaries[0]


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

    assert response.status_code == 200
    chat = _parse_sse_done_chat(response)
    messages = chat["messages"]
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

    messages = _parse_sse_done_chat(response)["messages"]
    assert len(messages) == 4
    assert messages[0]["content"] == "first"
    assert messages[2]["content"] == "second"


def test_send_message_sets_title_from_first_exchange():
    id_gen = SequentialIdGenerator()
    project_store = InMemoryProjectStore(id_gen)
    chat_store = InMemoryChatStore(id_gen)
    title_service = InMemoryTitleService(titles=["Python Debugging Help"])
    app.dependency_overrides[get_project_store] = lambda: project_store
    app.dependency_overrides[get_chat_store] = lambda: chat_store
    app.dependency_overrides[get_file_store] = lambda: InMemoryFileStore(id_gen)
    app.dependency_overrides[get_agent_service] = lambda: InMemoryAgentService()
    app.dependency_overrides[get_title_service] = lambda: title_service

    client = TestClient(app)
    project_id_local = client.post(
        "/api/projects/create",
        json={"title": "Test Project", "description": "For title tests"},
    ).json()["id"]
    chat_id = client.post(f"/api/projects/{project_id_local}/chats").json()["id"]

    client.post(
        f"/api/projects/{project_id_local}/chats/{chat_id}/messages",
        json={"content": "How do I fix this Python bug?"},
    )

    chat = client.get(f"/api/projects/{project_id_local}/chats/{chat_id}").json()
    assert chat["title"] == "Python Debugging Help"

    app.dependency_overrides.clear()


def test_send_message_retries_title_on_subsequent_message():
    id_gen = SequentialIdGenerator()
    project_store = InMemoryProjectStore(id_gen)
    chat_store = InMemoryChatStore(id_gen)
    # First call returns None (not enough context), second returns a title
    title_service = InMemoryTitleService(titles=[None, "Greeting Turned Discussion"])
    app.dependency_overrides[get_project_store] = lambda: project_store
    app.dependency_overrides[get_chat_store] = lambda: chat_store
    app.dependency_overrides[get_file_store] = lambda: InMemoryFileStore(id_gen)
    app.dependency_overrides[get_agent_service] = lambda: InMemoryAgentService()
    app.dependency_overrides[get_title_service] = lambda: title_service

    client = TestClient(app)
    project_id_local = client.post(
        "/api/projects/create",
        json={"title": "Test Project", "description": "For title tests"},
    ).json()["id"]
    chat_id = client.post(f"/api/projects/{project_id_local}/chats").json()["id"]

    client.post(
        f"/api/projects/{project_id_local}/chats/{chat_id}/messages",
        json={"content": "hi"},
    )
    assert client.get(f"/api/projects/{project_id_local}/chats/{chat_id}").json()["title"] is None

    client.post(
        f"/api/projects/{project_id_local}/chats/{chat_id}/messages",
        json={"content": "can you help me with something?"},
    )
    chat = client.get(f"/api/projects/{project_id_local}/chats/{chat_id}").json()
    assert chat["title"] == "Greeting Turned Discussion"

    app.dependency_overrides.clear()


def test_send_message_does_not_regenerate_title_once_set():
    id_gen = SequentialIdGenerator()
    project_store = InMemoryProjectStore(id_gen)
    chat_store = InMemoryChatStore(id_gen)
    title_service = InMemoryTitleService(titles=["First Title", "Second Title"])
    app.dependency_overrides[get_project_store] = lambda: project_store
    app.dependency_overrides[get_chat_store] = lambda: chat_store
    app.dependency_overrides[get_file_store] = lambda: InMemoryFileStore(id_gen)
    app.dependency_overrides[get_agent_service] = lambda: InMemoryAgentService()
    app.dependency_overrides[get_title_service] = lambda: title_service

    client = TestClient(app)
    project_id_local = client.post(
        "/api/projects/create",
        json={"title": "Test Project", "description": "For title tests"},
    ).json()["id"]
    chat_id = client.post(f"/api/projects/{project_id_local}/chats").json()["id"]

    client.post(
        f"/api/projects/{project_id_local}/chats/{chat_id}/messages",
        json={"content": "first message"},
    )
    client.post(
        f"/api/projects/{project_id_local}/chats/{chat_id}/messages",
        json={"content": "second message"},
    )

    chat = client.get(f"/api/projects/{project_id_local}/chats/{chat_id}").json()
    assert chat["title"] == "First Title"

    app.dependency_overrides.clear()
