from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException

from app.dependencies import get_id_generator, get_project_store
from app.models.project import Prompt, PromptCreate, Project
from app.store.id_generator import IdGenerator
from app.store.project_store import ProjectStore

router = APIRouter(prefix="/api/projects")


@router.post("/{project_id}/prompts", status_code=201)
async def add_prompt(
    project_id: str,
    body: PromptCreate,
    project_store: Annotated[ProjectStore, Depends(get_project_store)],
    id_generator: Annotated[IdGenerator, Depends(get_id_generator)],
) -> Project:
    project = await project_store.get_by_id(project_id)
    if project is None:
        raise HTTPException(status_code=404, detail="Project not found")

    prompt = Prompt(prompt_id=id_generator.generate(), name=body.name, content=body.content)
    return await project_store.add_prompt(project_id, prompt)
