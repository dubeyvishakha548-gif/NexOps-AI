from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class KnowledgeArticleCreate(BaseModel):
    title: str = Field(min_length=3, max_length=200)
    category: str = Field(min_length=2, max_length=100)
    symptoms: str = Field(min_length=5)
    root_cause: str = Field(min_length=5)
    solution: str = Field(min_length=5)
    tags: str | None = None


class KnowledgeArticleResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    category: str
    symptoms: str
    root_cause: str
    solution: str
    tags: str | None
    created_at: datetime
