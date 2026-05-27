from pydantic import BaseModel, field_validator


class FileMetadata(BaseModel):
    file_id: str
    filename: str
    content_type: str
    size: int


class ProjectCreate(BaseModel):
    title: str
    description: str

    @field_validator("title", "description")
    @classmethod
    def must_not_be_blank(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("must not be blank")
        return v


class Project(BaseModel):
    id: str
    title: str
    description: str
    files: list[FileMetadata] = []
