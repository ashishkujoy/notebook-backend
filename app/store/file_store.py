from abc import ABC, abstractmethod

from bson import ObjectId
from fastapi import UploadFile
from motor.motor_asyncio import AsyncIOMotorGridFSBucket

from app.models.project import FileMetadata
from app.store.id_generator import IdGenerator


class FileStore(ABC):
    @abstractmethod
    async def save(self, file: UploadFile) -> FileMetadata: ...

    @abstractmethod
    async def get_content(self, file_id: str) -> bytes: ...

    @abstractmethod
    async def delete(self, file_id: str) -> None: ...


class GridFSFileStore(FileStore):
    def __init__(self, bucket: AsyncIOMotorGridFSBucket) -> None:
        self._bucket = bucket

    async def save(self, file: UploadFile) -> FileMetadata:
        contents = await file.read()
        grid_in = self._bucket.open_upload_stream(
            file.filename,
            metadata={"content_type": file.content_type},
        )
        await grid_in.write(contents)
        await grid_in.close()
        return FileMetadata(
            file_id=str(grid_in._id),
            filename=file.filename or "unknown",
            content_type=file.content_type or "application/octet-stream",
            size=len(contents),
        )

    async def get_content(self, file_id: str) -> bytes:
        stream = await self._bucket.open_download_stream(ObjectId(file_id))
        return await stream.read()

    async def delete(self, file_id: str) -> None:
        await self._bucket.delete(ObjectId(file_id))


class InMemoryFileStore(FileStore):
    def __init__(self, id_generator: IdGenerator) -> None:
        self._files: dict[str, bytes] = {}
        self._metadata: dict[str, FileMetadata] = {}
        self._id_generator = id_generator

    async def save(self, file: UploadFile) -> FileMetadata:
        contents = await file.read()
        file_id = self._id_generator.generate()
        metadata = FileMetadata(
            file_id=file_id,
            filename=file.filename or "unknown",
            content_type=file.content_type or "application/octet-stream",
            size=len(contents),
        )
        self._files[file_id] = contents
        self._metadata[file_id] = metadata
        return metadata

    async def get_content(self, file_id: str) -> bytes:
        return self._files.get(file_id, b"")

    async def delete(self, file_id: str) -> None:
        self._files.pop(file_id, None)
        self._metadata.pop(file_id, None)
