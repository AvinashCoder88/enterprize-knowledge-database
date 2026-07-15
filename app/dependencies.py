from functools import lru_cache

from app.core.config import get_settings
from app.graph.workflow import AssistantWorkflow
from app.services.bedrock_service import BedrockService
from app.services.dynamodb_service import DynamoDBService
from app.services.kendra_service import KendraService
from app.services.vector_service import VectorService


@lru_cache
def get_workflow() -> AssistantWorkflow:
    settings = get_settings()
    bedrock = BedrockService(settings)
    return AssistantWorkflow(
        settings=settings,
        kendra=KendraService(settings),
        bedrock=bedrock,
        vector=VectorService(settings, bedrock),
        state_store=DynamoDBService(settings),
    )


@lru_cache
def get_state_store() -> DynamoDBService:
    return DynamoDBService(get_settings())
