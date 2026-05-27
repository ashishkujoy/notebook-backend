from typing import Annotated

from fastapi import APIRouter, Depends

from app.dependencies import get_project_store
from app.models.project import Project, ProjectCreate
from app.store.project_store import ProjectStore

router = APIRouter(prefix="/api/projects")


@router.get("")
async def get_projects(
    store: Annotated[ProjectStore, Depends(get_project_store)],
) -> list[Project]:
    return await store.get_all()


@router.post("/create", status_code=201)
async def create_project(
    body: ProjectCreate,
    store: Annotated[ProjectStore, Depends(get_project_store)],
) -> Project:
    return await store.create(body.title, body.description)
