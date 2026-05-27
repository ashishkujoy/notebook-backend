from abc import ABC, abstractmethod

from motor.motor_asyncio import AsyncIOMotorDatabase

from app.models.project import FileMetadata, Project
from app.store.id_generator import IdGenerator


class ProjectStore(ABC):
    @abstractmethod
    async def create(self, title: str, description: str) -> Project: ...

    @abstractmethod
    async def get_all(self) -> list[Project]: ...

    @abstractmethod
    async def get_by_id(self, project_id: str) -> Project | None: ...

    @abstractmethod
    async def add_files(self, project_id: str, files: list[FileMetadata]) -> Project: ...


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

    async def get_all(self) -> list[Project]:
        return list(self._projects.values())

    async def get_by_id(self, project_id: str) -> Project | None:
        return self._projects.get(project_id)

    async def add_files(self, project_id: str, files: list[FileMetadata]) -> Project:
        project = self._projects[project_id]
        updated = project.model_copy(update={"files": project.files + files})
        self._projects[project_id] = updated
        return updated


class MongoProjectStore(ProjectStore):
    def __init__(self, db: AsyncIOMotorDatabase, id_generator: IdGenerator) -> None:
        self._collection = db["projects"]
        self._id_generator = id_generator

    async def create(self, title: str, description: str) -> Project:
        project_id = self._id_generator.generate()
        await self._collection.insert_one(
            {"_id": project_id, "title": title, "description": description, "files": []}
        )
        return Project(id=project_id, title=title, description=description)

    async def get_all(self) -> list[Project]:
        cursor = self._collection.find()
        return [
            Project(
                id=doc["_id"],
                title=doc["title"],
                description=doc["description"],
                files=[FileMetadata(**f) for f in doc.get("files", [])],
            )
            async for doc in cursor
        ]

    async def get_by_id(self, project_id: str) -> Project | None:
        doc = await self._collection.find_one({"_id": project_id})
        if doc is None:
            return None
        return Project(
            id=doc["_id"],
            title=doc["title"],
            description=doc["description"],
            files=[FileMetadata(**f) for f in doc.get("files", [])],
        )

    async def add_files(self, project_id: str, files: list[FileMetadata]) -> Project:
        file_dicts = [f.model_dump() for f in files]
        await self._collection.update_one(
            {"_id": project_id},
            {"$push": {"files": {"$each": file_dicts}}},
        )
        doc = await self._collection.find_one({"_id": project_id})
        return Project(
            id=doc["_id"],
            title=doc["title"],
            description=doc["description"],
            files=[FileMetadata(**f) for f in doc.get("files", [])],
        )
