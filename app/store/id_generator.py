from abc import ABC, abstractmethod
from uuid import uuid4


class IdGenerator(ABC):
    @abstractmethod
    def generate(self) -> str: ...


class UUIDGenerator(IdGenerator):
    def generate(self) -> str:
        return str(uuid4())
