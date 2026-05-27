from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, UploadFile

from app.dependencies import get_file_store, get_project_store
from app.models.project import Project
from app.store.file_store import FileStore
from app.store.project_store import ProjectStore

router = APIRouter(prefix="/api/projects")


@router.post("/{project_id}/files", status_code=201)
async def upload_files(
    project_id: str,
    files: list[UploadFile],
    project_store: Annotated[ProjectStore, Depends(get_project_store)],
    file_store: Annotated[FileStore, Depends(get_file_store)],
) -> Project:
    project = await project_store.get_by_id(project_id)
    if project is None:
        raise HTTPException(status_code=404, detail="Project not found")

    saved = []
    try:
        for file in files:
            metadata = await file_store.save(file)
            saved.append(metadata)
    except Exception:
        for m in saved:
            await file_store.delete(m.file_id)
        raise

    return await project_store.add_files(project_id, saved)
