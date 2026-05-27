from functools import lru_cache

from fastapi import Request

from app.store.file_store import FileStore, GridFSFileStore
from app.store.id_generator import IdGenerator, UUIDGenerator
from app.store.project_store import MongoProjectStore, ProjectStore


@lru_cache
def get_id_generator() -> IdGenerator:
    return UUIDGenerator()


def get_project_store(request: Request) -> ProjectStore:
    return MongoProjectStore(request.app.state.db, get_id_generator())


def get_file_store(request: Request) -> FileStore:
    return GridFSFileStore(request.app.state.gridfs_bucket)
