from typing import Any

from pydantic import BaseModel, Field, field_validator


class SearchFilters(BaseModel):
    application: str | None = Field(default=None, max_length=100)
    environment: str | None = Field(default=None, max_length=50)
    document_type: str | None = Field(default=None, max_length=100)


class ChatRequest(BaseModel):
    user_id: str = Field(min_length=1, max_length=128)
    session_id: str = Field(min_length=1, max_length=128)
    question: str = Field(min_length=2, max_length=4000)
    groups: list[str] = Field(default_factory=list, max_length=50)
    filters: SearchFilters = Field(default_factory=SearchFilters)

    @field_validator("question")
    @classmethod
    def normalize_question(cls, value: str) -> str:
        return " ".join(value.split())


class Source(BaseModel):
    source_id: str
    title: str
    excerpt: str
    uri: str | None = None
    score: float | None = None
    source_type: str
    metadata: dict[str, Any] = Field(default_factory=dict)


class ChatResponse(BaseModel):
    request_id: str
    answer: str
    confidence: float
    question_type: str
    sources: list[Source]
    warnings: list[str] = Field(default_factory=list)


class FeedbackRequest(BaseModel):
    request_id: str = Field(min_length=1, max_length=128)
    user_id: str = Field(min_length=1, max_length=128)
    rating: int = Field(ge=1, le=5)
    comment: str | None = Field(default=None, max_length=2000)
