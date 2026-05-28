from abc import ABC, abstractmethod
from datetime import datetime, timezone

from motor.motor_asyncio import AsyncIOMotorDatabase

from app.models.chat import Chat, ChatMessage, ChatSummary
from app.store.id_generator import IdGenerator


def _now() -> datetime:
    return datetime.now(timezone.utc)


class ChatStore(ABC):
    @abstractmethod
    async def create(self, project_id: str) -> Chat: ...

    @abstractmethod
    async def get_by_id(self, chat_id: str) -> Chat | None: ...

    @abstractmethod
    async def get_by_project_id(self, project_id: str) -> list[ChatSummary]: ...

    @abstractmethod
    async def append_messages(self, chat_id: str, messages: list[ChatMessage]) -> Chat: ...

    @abstractmethod
    async def update_title(self, chat_id: str, title: str) -> Chat: ...


class InMemoryChatStore(ChatStore):
    def __init__(self, id_generator: IdGenerator) -> None:
        self._chats: dict[str, Chat] = {}
        self._id_generator = id_generator

    async def create(self, project_id: str) -> Chat:
        chat = Chat(id=self._id_generator.generate(), project_id=project_id)
        self._chats[chat.id] = chat
        return chat

    async def get_by_id(self, chat_id: str) -> Chat | None:
        return self._chats.get(chat_id)

    async def get_by_project_id(self, project_id: str) -> list[ChatSummary]:
        chats = [c for c in self._chats.values() if c.project_id == project_id]
        chats.sort(key=lambda c: c.updated_at, reverse=True)
        return [ChatSummary(id=c.id, title=c.title, updated_at=c.updated_at) for c in chats]

    async def append_messages(self, chat_id: str, messages: list[ChatMessage]) -> Chat:
        chat = self._chats[chat_id]
        updated = chat.model_copy(update={"messages": chat.messages + messages, "updated_at": _now()})
        self._chats[chat_id] = updated
        return updated

    async def update_title(self, chat_id: str, title: str) -> Chat:
        chat = self._chats[chat_id]
        updated = chat.model_copy(update={"title": title, "updated_at": _now()})
        self._chats[chat_id] = updated
        return updated


class MongoChatStore(ChatStore):
    def __init__(self, db: AsyncIOMotorDatabase, id_generator: IdGenerator) -> None:
        self._collection = db["chats"]
        self._id_generator = id_generator

    def _doc_to_chat(self, doc: dict) -> Chat:
        return Chat(
            id=doc["_id"],
            project_id=doc["project_id"],
            title=doc.get("title"),
            messages=[ChatMessage(**m) for m in doc.get("messages", [])],
            updated_at=doc.get("updated_at", _now()),
        )

    async def create(self, project_id: str) -> Chat:
        chat_id = self._id_generator.generate()
        now = _now()
        await self._collection.insert_one(
            {"_id": chat_id, "project_id": project_id, "messages": [], "updated_at": now}
        )
        return Chat(id=chat_id, project_id=project_id, updated_at=now)

    async def get_by_id(self, chat_id: str) -> Chat | None:
        doc = await self._collection.find_one({"_id": chat_id})
        if doc is None:
            return None
        return self._doc_to_chat(doc)

    async def get_by_project_id(self, project_id: str) -> list[ChatSummary]:
        cursor = self._collection.find(
            {"project_id": project_id},
            {"title": 1, "updated_at": 1},
        ).sort("updated_at", -1)
        docs = await cursor.to_list(length=None)
        return [
            ChatSummary(id=doc["_id"], title=doc.get("title"), updated_at=doc["updated_at"])
            for doc in docs
        ]

    async def append_messages(self, chat_id: str, messages: list[ChatMessage]) -> Chat:
        message_dicts = [m.model_dump() for m in messages]
        await self._collection.update_one(
            {"_id": chat_id},
            {"$push": {"messages": {"$each": message_dicts}}, "$set": {"updated_at": _now()}},
        )
        return await self.get_by_id(chat_id)

    async def update_title(self, chat_id: str, title: str) -> Chat:
        await self._collection.update_one(
            {"_id": chat_id},
            {"$set": {"title": title, "updated_at": _now()}},
        )
        return await self.get_by_id(chat_id)
