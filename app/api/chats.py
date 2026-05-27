from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException

from app.agent_service import AgentService
from app.dependencies import get_agent_service, get_chat_store, get_project_store
from app.models.chat import Chat, ChatMessage, SendMessageRequest
from app.store.chat_store import ChatStore
from app.store.project_store import ProjectStore

router = APIRouter(prefix="/api/projects/{project_id}/chats")


@router.post("", status_code=201)
async def create_chat(
    project_id: str,
    project_store: Annotated[ProjectStore, Depends(get_project_store)],
    chat_store: Annotated[ChatStore, Depends(get_chat_store)],
) -> Chat:
    project = await project_store.get_by_id(project_id)
    if project is None:
        raise HTTPException(status_code=404, detail="Project not found")
    return await chat_store.create(project_id)


@router.get("/{chat_id}")
async def get_chat(
    project_id: str,
    chat_id: str,
    chat_store: Annotated[ChatStore, Depends(get_chat_store)],
) -> Chat:
    chat = await chat_store.get_by_id(chat_id)
    if chat is None or chat.project_id != project_id:
        raise HTTPException(status_code=404, detail="Chat not found")
    return chat


@router.post("/{chat_id}/messages", status_code=201)
async def send_message(
    project_id: str,
    chat_id: str,
    body: SendMessageRequest,
    chat_store: Annotated[ChatStore, Depends(get_chat_store)],
    agent_service: Annotated[AgentService, Depends(get_agent_service)],
) -> Chat:
    chat = await chat_store.get_by_id(chat_id)
    if chat is None or chat.project_id != project_id:
        raise HTTPException(status_code=404, detail="Chat not found")

    reply = await agent_service.get_response(body.content, chat.messages)
    user_message = ChatMessage(role="user", content=body.content)
    assistant_message = ChatMessage(role="assistant", content=reply)

    return await chat_store.append_messages(chat_id, [user_message, assistant_message])
