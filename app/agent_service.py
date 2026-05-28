from abc import ABC, abstractmethod
from collections.abc import AsyncIterator
from dataclasses import dataclass

from pydantic_ai import Agent
from pydantic_ai.messages import ModelRequest, ModelResponse, TextPart, UserPromptPart
from pydantic_ai.models.anthropic import AnthropicModelSettings

from app.models.chat import ChatMessage


@dataclass
class FileContent:
    filename: str
    content_type: str
    text: str


class AgentService(ABC):
    @abstractmethod
    def stream_response(
        self, user_message: str, history: list[ChatMessage], file_contents: list[FileContent]
    ) -> AsyncIterator[str]: ...


def _build_file_instructions(file_contents: list[FileContent]) -> str | None:
    if not file_contents:
        return None
    parts = ["The following project files are available as context. Use them when answering questions.\n"]
    for fc in file_contents:
        parts.append(f'<file name="{fc.filename}" type="{fc.content_type}">')
        parts.append(fc.text)
        parts.append("</file>")
    return "\n".join(parts)


class PydanticAIAgentService(AgentService):
    def __init__(self, agent: Agent) -> None:
        self._agent = agent

    async def stream_response(
        self, user_message: str, history: list[ChatMessage], file_contents: list[FileContent]
    ) -> AsyncIterator[str]:
        message_history = [
            ModelRequest(parts=[UserPromptPart(content=msg.content)])
            if msg.role == "user"
            else ModelResponse(parts=[TextPart(content=msg.content)], model_name="stored")
            for msg in history
        ]

        instructions = _build_file_instructions(file_contents)
        model_settings = (
            AnthropicModelSettings(anthropic_cache_instructions=True) if instructions else None
        )

        async with self._agent.run_stream(
            user_message,
            message_history=message_history,
            instructions=instructions,
            model_settings=model_settings,
        ) as result:
            async for chunk in result.stream_text(delta=True):
                yield chunk


class InMemoryAgentService(AgentService):
    def __init__(self, reply: str = "test response") -> None:
        self._reply = reply

    async def stream_response(
        self, user_message: str, history: list[ChatMessage], file_contents: list[FileContent]
    ) -> AsyncIterator[str]:
        yield self._reply
