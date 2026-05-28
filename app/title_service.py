from abc import ABC, abstractmethod

from pydantic import BaseModel, Field
from pydantic_ai import Agent

from app.models.chat import ChatMessage


class TitleResult(BaseModel):
    title: str | None = Field(
        None,
        description="Concise 3-7 word title, or null if there is not enough context yet",
    )


class TitleService(ABC):
    @abstractmethod
    async def generate_title(self, messages: list[ChatMessage]) -> str | None: ...


class PydanticAITitleService(TitleService):
    def __init__(self, agent: Agent) -> None:
        self._agent = agent

    async def generate_title(self, messages: list[ChatMessage]) -> str | None:
        conversation = "\n".join(f"{m.role}: {m.content}" for m in messages[:6])
        result = await self._agent.run(conversation)
        return result.output.title


class InMemoryTitleService(TitleService):
    def __init__(self, titles: list[str | None] | None = None) -> None:
        self._titles = titles if titles is not None else ["Test Chat"]
        self._call_count = 0

    async def generate_title(self, messages: list[ChatMessage]) -> str | None:
        idx = min(self._call_count, len(self._titles) - 1)
        title = self._titles[idx]
        self._call_count += 1
        return title
