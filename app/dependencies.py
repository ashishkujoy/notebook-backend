from functools import lru_cache

from fastapi import Request
from pydantic_ai import Agent

from app.agent_service import AgentService, PydanticAIAgentService
from app.config import settings
from app.store.chat_store import ChatStore, MongoChatStore
from app.store.file_store import FileStore, GridFSFileStore
from app.store.id_generator import IdGenerator, UUIDGenerator
from app.store.project_store import MongoProjectStore, ProjectStore
from app.title_service import TitleResult, TitleService, PydanticAITitleService


@lru_cache
def get_id_generator() -> IdGenerator:
    return UUIDGenerator()


@lru_cache
def get_ai_agent() -> Agent:
    return Agent(
        f"anthropic:{settings.ai_model}",
        system_prompt="You are a helpful assistant for an AI notebook app. Answer questions clearly and concisely.",
    )


@lru_cache
def get_title_agent() -> Agent:
    return Agent(
        f"anthropic:{settings.ai_model}",
        output_type=TitleResult,
        system_prompt=(
            "Generate a concise 3-7 word title for the given conversation. "
            "Set title to null if the conversation lacks enough context for a meaningful title "
            "(e.g., it is only a greeting or a single very short message)."
        ),
    )


def get_project_store(request: Request) -> ProjectStore:
    return MongoProjectStore(request.app.state.db, get_id_generator())


def get_file_store(request: Request) -> FileStore:
    return GridFSFileStore(request.app.state.gridfs_bucket)


def get_chat_store(request: Request) -> ChatStore:
    return MongoChatStore(request.app.state.db, get_id_generator())


def get_agent_service() -> AgentService:
    return PydanticAIAgentService(get_ai_agent())


def get_title_service() -> TitleService:
    return PydanticAITitleService(get_title_agent())
