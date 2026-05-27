from functools import lru_cache

from app.store.id_generator import IdGenerator, UUIDGenerator
from app.store.project_store import InMemoryProjectStore, ProjectStore


@lru_cache
def get_id_generator() -> IdGenerator:
    return UUIDGenerator()


@lru_cache
def get_project_store() -> ProjectStore:
    return InMemoryProjectStore(get_id_generator())
