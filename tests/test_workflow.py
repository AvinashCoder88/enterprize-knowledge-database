from app.core.config import Settings
from app.graph.workflow import AssistantWorkflow
from app.services.bedrock_service import BedrockService
from app.services.dynamodb_service import DynamoDBService
from app.services.kendra_service import KendraService
from app.services.vector_service import VectorService


def build_workflow() -> AssistantWorkflow:
    settings = Settings(app_mode="mock", enable_vector_search=False)
    bedrock = BedrockService(settings)
    return AssistantWorkflow(
        settings,
        KendraService(settings),
        bedrock,
        VectorService(settings, bedrock),
        DynamoDBService(settings),
    )


def test_document_classification() -> None:
    result = build_workflow().invoke(
        {
            "request_id": "r1",
            "user_id": "u1",
            "session_id": "s1",
            "question": "Where is the PA3 KPI runbook?",
            "groups": [],
            "filters": {},
            "warnings": [],
        }
    )
    assert result["question_type"] == "DOCUMENTATION"
    assert result["answer"]


def test_incident_classification() -> None:
    result = build_workflow().invoke(
        {
            "request_id": "r2",
            "user_id": "u1",
            "session_id": "s1",
            "question": "Why did the job fail?",
            "groups": [],
            "filters": {},
            "warnings": [],
        }
    )
    assert result["question_type"] == "INCIDENT"
