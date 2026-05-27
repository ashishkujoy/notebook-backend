from abc import ABC, abstractmethod

from pydantic_ai import Agent
from pydantic_ai.messages import ModelRequest, ModelResponse, TextPart, UserPromptPart

from app.models.chat import ChatMessage


class AgentService(ABC):
    @abstractmethod
    async def get_response(self, user_message: str, history: list[ChatMessage]) -> str: ...


class PydanticAIAgentService(AgentService):
    def __init__(self, agent: Agent) -> None:
        self._agent = agent

    async def get_response(self, user_message: str, history: list[ChatMessage]) -> str:
        message_history = [
            ModelRequest(parts=[UserPromptPart(content=msg.content)])
            if msg.role == "user"
            else ModelResponse(parts=[TextPart(content=msg.content)], model_name="stored")
            for msg in history
        ]
        result = await self._agent.run(user_message, message_history=message_history)
        return result.output


class InMemoryAgentService(AgentService):
    def __init__(self, reply: str = "test response") -> None:
        self._reply = reply

    async def get_response(self, user_message: str, history: list[ChatMessage]) -> str:
        return self._reply
