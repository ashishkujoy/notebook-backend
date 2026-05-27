import pytest
from fastapi.testclient import TestClient

from app.dependencies import get_file_store, get_id_generator, get_project_store
from app.main import app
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
    file_store = InMemoryFileStore(id_gen)
    app.dependency_overrides[get_project_store] = lambda: project_store
    app.dependency_overrides[get_file_store] = lambda: file_store
    app.dependency_overrides[get_id_generator] = lambda: id_gen
    yield TestClient(app)
    app.dependency_overrides.clear()


@pytest.fixture
def project_id(client):
    resp = client.post(
        "/api/projects/create",
        json={"title": "My Project", "description": "A test project"},
    )
    return resp.json()["id"]


def test_upload_file_returns_201_with_project(client, project_id):
    response = client.post(
        f"/api/projects/{project_id}/files",
        files=[("files", ("hello.txt", b"hello world", "text/plain"))],
    )

    assert response.status_code == 201
    body = response.json()
    assert body["id"] == project_id
    assert len(body["files"]) == 1
    file = body["files"][0]
    assert file["filename"] == "hello.txt"
    assert file["content_type"] == "text/plain"
    assert file["size"] == 11


def test_upload_multiple_files(client, project_id):
    response = client.post(
        f"/api/projects/{project_id}/files",
        files=[
            ("files", ("a.txt", b"file a", "text/plain")),
            ("files", ("b.txt", b"file b", "text/plain")),
        ],
    )

    assert response.status_code == 201
    body = response.json()
    assert len(body["files"]) == 2
    filenames = {f["filename"] for f in body["files"]}
    assert filenames == {"a.txt", "b.txt"}


def test_upload_files_accumulate_across_requests(client, project_id):
    client.post(
        f"/api/projects/{project_id}/files",
        files=[("files", ("first.txt", b"first", "text/plain"))],
    )
    response = client.post(
        f"/api/projects/{project_id}/files",
        files=[("files", ("second.txt", b"second", "text/plain"))],
    )

    assert response.status_code == 201
    body = response.json()
    assert len(body["files"]) == 2
    filenames = {f["filename"] for f in body["files"]}
    assert filenames == {"first.txt", "second.txt"}


def test_upload_files_to_nonexistent_project_returns_404(client):
    response = client.post(
        "/api/projects/nonexistent/files",
        files=[("files", ("hello.txt", b"hello", "text/plain"))],
    )

    assert response.status_code == 404
