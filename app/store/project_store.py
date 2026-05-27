from abc import ABC, abstractmethod

from app.models.project import Project
from app.store.id_generator import IdGenerator


class ProjectStore(ABC):
    @abstractmethod
    def create(self, title: str, description: str) -> Project: ...


class InMemoryProjectStore(ProjectStore):
    def __init__(self, id_generator: IdGenerator) -> None:
        self._projects: dict[str, Project] = {}
        self._id_generator = id_generator

    def create(self, title: str, description: str) -> Project:
        project = Project(
            id=self._id_generator.generate(),
            title=title,
            description=description,
        )
        self._projects[project.id] = project
        return project
