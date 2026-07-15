from typing import Any, TypedDict

from app.models.api import Source


class AssistantState(TypedDict, total=False):
    request_id: str
    user_id: str
    session_id: str
    question: str
    groups: list[str]
    filters: dict[str, Any]
    question_type: str
    kendra_results: list[Source]
    vector_results: list[Source]
    sources: list[Source]
    answer: str
    confidence: float
    warnings: list[str]
