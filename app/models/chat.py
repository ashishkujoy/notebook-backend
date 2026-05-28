from datetime import datetime, timezone
from typing import Literal

from pydantic import BaseModel, Field


def _now() -> datetime:
    return datetime.now(timezone.utc)


class ChatMessage(BaseModel):
    role: Literal["user", "assistant"]
    content: str


class Chat(BaseModel):
    id: str
    project_id: str
    title: str | None = None
    messages: list[ChatMessage] = []
    updated_at: datetime = Field(default_factory=_now)


class ChatSummary(BaseModel):
    id: str
    title: str | None = None
    updated_at: datetime


class SendMessageRequest(BaseModel):
    content: str
