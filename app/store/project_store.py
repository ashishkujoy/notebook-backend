from abc import ABC, abstractmethod

from motor.motor_asyncio import AsyncIOMotorDatabase

from app.models.project import Project
from app.store.id_generator import IdGenerator


class ProjectStore(ABC):
    @abstractmethod
    async def create(self, title: str, description: str) -> Project: ...


class InMemoryProjectStore(ProjectStore):
    def __init__(self, id_generator: IdGenerator) -> None:
        self._projects: dict[str, Project] = {}
        self._id_generator = id_generator

    async def create(self, title: str, description: str) -> Project:
        project = Project(
            id=self._id_generator.generate(),
            title=title,
            description=description,
        )
        self._projects[project.id] = project
        return project


class MongoProjectStore(ProjectStore):
    def __init__(self, db: AsyncIOMotorDatabase, id_generator: IdGenerator) -> None:
        self._collection = db["projects"]
        self._id_generator = id_generator

    async def create(self, title: str, description: str) -> Project:
        project_id = self._id_generator.generate()
        await self._collection.insert_one(
            {"_id": project_id, "title": title, "description": description}
        )
        return Project(id=project_id, title=title, description=description)
