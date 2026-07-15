import uuid

from fastapi import APIRouter, Depends, HTTPException, status

from app.core.config import Settings, get_settings
from app.dependencies import get_state_store, get_workflow
from app.graph.state import AssistantState
from app.graph.workflow import AssistantWorkflow
from app.models.api import ChatRequest, ChatResponse, FeedbackRequest
from app.services.dynamodb_service import DynamoDBService

router = APIRouter()


@router.get("/health/live")
def live() -> dict[str, str]:
    return {"status": "live"}


@router.get("/health/ready")
def ready(settings: Settings = Depends(get_settings)) -> dict[str, str]:
    try:
        settings.validate_aws_runtime()
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    return {"status": "ready", "mode": settings.app_mode}


@router.post("/api/v1/chat", response_model=ChatResponse)
def chat(
    request: ChatRequest,
    workflow: AssistantWorkflow = Depends(get_workflow),
    settings: Settings = Depends(get_settings),
) -> ChatResponse:
    if len(request.question) > settings.max_question_length:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Question exceeds configured maximum length.",
        )

    request_id = str(uuid.uuid4())
    initial: AssistantState = {
        "request_id": request_id,
        "user_id": request.user_id,
        "session_id": request.session_id,
        "question": request.question,
        "groups": request.groups,
        "filters": request.filters.model_dump(exclude_none=True),
        "warnings": [],
    }
    try:
        result = workflow.invoke(initial)
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="The assistant could not complete the request.",
        ) from exc

    return ChatResponse(
        request_id=request_id,
        answer=result.get("answer", "No answer was generated."),
        confidence=result.get("confidence", 0.0),
        question_type=result.get("question_type", "UNKNOWN"),
        sources=result.get("sources", []),
        warnings=result.get("warnings", []),
    )


@router.post("/api/v1/feedback", status_code=202)
def feedback(
    request: FeedbackRequest,
    state_store: DynamoDBService = Depends(get_state_store),
) -> dict[str, str]:
    try:
        state_store.save_feedback(
            request.request_id, request.user_id, request.rating, request.comment
        )
    except Exception as exc:
        raise HTTPException(status_code=502, detail="Could not save feedback.") from exc
    return {"status": "accepted"}
