from pydantic import BaseModel, field_validator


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
