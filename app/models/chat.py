from typing import Literal

from pydantic import BaseModel


class ChatMessage(BaseModel):
    role: Literal["user", "assistant"]
    content: str


class Chat(BaseModel):
    id: str
    project_id: str
    messages: list[ChatMessage] = []


class SendMessageRequest(BaseModel):
    content: str
