# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Commands

This project uses [uv](https://docs.astral.sh/uv/) for dependency management.

```bash
# Run the dev server
uv run uvicorn app.main:app --reload

# Run all tests
uv run pytest

# Run a single test file
uv run pytest tests/test_projects.py

# Run a single test by name
uv run pytest tests/test_projects.py::test_create_project_returns_201_with_project
```

## Architecture

This is a FastAPI backend for an AI notebook app. MongoDB is the production database (via Motor async driver); GridFS stores uploaded files.

**Request flow:** `app/main.py` → router in `app/api/` → store in `app/store/` → MongoDB

**Dependency injection** (`app/dependencies.py`) wires stores to requests via `app.state.db` (set in the `lifespan` handler). Each request gets a fresh store instance bound to the MongoDB connection; `get_id_generator` is `lru_cache`d (singleton).

**Store pattern:** Every store has an abstract base class (e.g., `ProjectStore`, `ChatStore`, `FileStore`) with two concrete implementations:
- `InMemory*` — used in tests via `app.dependency_overrides`
- `Mongo*` / `GridFS*` — used in production

Tests never hit MongoDB; they override dependencies with in-memory stores. `IdGenerator` is also abstracted so tests can inject fixed or sequential IDs for deterministic assertions.

**Data model:** A `Project` owns a list of `FileMetadata` (stored in GridFS, referenced by `file_id`) and a list of `Prompt`. A `Chat` belongs to a project and holds an ordered list of `ChatMessage` (role: `user` | `assistant`).

**Configuration** (`app/config.py`): reads `MONGODB_URI` (default `mongodb://localhost:27017`) and `MONGODB_DB_NAME` (default `notebook`) from environment. A `.env` file is present locally.

## Current state

The chat send-message endpoint (`POST /api/projects/{project_id}/chats/{chat_id}/messages`) always returns a hardcoded `"hello"` assistant reply — AI integration is not yet implemented.
