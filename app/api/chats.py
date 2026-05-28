import json
from typing import Annotated

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from fastapi.responses import StreamingResponse

from app.agent_service import AgentService, FileContent
from app.dependencies import get_agent_service, get_chat_store, get_file_store, get_project_store, get_title_service
from app.models.chat import Chat, ChatMessage, ChatSummary, SendMessageRequest
from app.store.chat_store import ChatStore
from app.store.file_store import FileStore
from app.store.project_store import ProjectStore
from app.title_service import TitleService

router = APIRouter(prefix="/api/projects/{project_id}/chats")

_TEXT_CONTENT_TYPES = {"application/json", "application/xml", "application/yaml"}


def _is_text(content_type: str) -> bool:
    return content_type.startswith("text/") or content_type in _TEXT_CONTENT_TYPES


@router.get("")
async def list_chats(
    project_id: str,
    project_store: Annotated[ProjectStore, Depends(get_project_store)],
    chat_store: Annotated[ChatStore, Depends(get_chat_store)],
) -> list[ChatSummary]:
    project = await project_store.get_by_id(project_id)
    if project is None:
        raise HTTPException(status_code=404, detail="Project not found")
    return await chat_store.get_by_project_id(project_id)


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


async def _generate_and_set_title(
    messages: list[ChatMessage],
    chat_id: str,
    chat_store: ChatStore,
    title_service: TitleService,
) -> None:
    title = await title_service.generate_title(messages)
    if title:
        await chat_store.update_title(chat_id, title)


@router.post("/{chat_id}/messages")
async def send_message(
    project_id: str,
    chat_id: str,
    body: SendMessageRequest,
    background_tasks: BackgroundTasks,
    chat_store: Annotated[ChatStore, Depends(get_chat_store)],
    project_store: Annotated[ProjectStore, Depends(get_project_store)],
    file_store: Annotated[FileStore, Depends(get_file_store)],
    agent_service: Annotated[AgentService, Depends(get_agent_service)],
    title_service: Annotated[TitleService, Depends(get_title_service)],
) -> StreamingResponse:
    chat = await chat_store.get_by_id(chat_id)
    if chat is None or chat.project_id != project_id:
        raise HTTPException(status_code=404, detail="Chat not found")

    project = await project_store.get_by_id(project_id)
    if project is None:
        raise HTTPException(status_code=404, detail="Project not found")

    file_contents: list[FileContent] = []
    for file_meta in project.files:
        if not _is_text(file_meta.content_type):
            continue
        try:
            raw = await file_store.get_content(file_meta.file_id)
            file_contents.append(
                FileContent(
                    filename=file_meta.filename,
                    content_type=file_meta.content_type,
                    text=raw.decode("utf-8", errors="replace"),
                )
            )
        except Exception:
            pass

    async def event_stream():
        chunks: list[str] = []
        async for chunk in agent_service.stream_response(body.content, chat.messages, file_contents):
            chunks.append(chunk)
            yield f"data: {json.dumps({'type': 'chunk', 'content': chunk})}\n\n"

        full_reply = "".join(chunks)
        user_message = ChatMessage(role="user", content=body.content)
        assistant_message = ChatMessage(role="assistant", content=full_reply)
        updated_chat = await chat_store.append_messages(chat_id, [user_message, assistant_message])

        if updated_chat.title is None:
            background_tasks.add_task(
                _generate_and_set_title,
                updated_chat.messages,
                chat_id,
                chat_store,
                title_service,
            )

        yield f"data: {json.dumps({'type': 'done', 'chat': updated_chat.model_dump(mode='json')})}\n\n"

    return StreamingResponse(event_stream(), media_type="text/event-stream", background=background_tasks)
