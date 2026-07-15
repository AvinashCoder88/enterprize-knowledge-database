import logging
from typing import Literal

from langgraph.graph import END, START, StateGraph

from app.core.config import Settings
from app.graph.state import AssistantState
from app.models.api import Source
from app.services.bedrock_service import BedrockService
from app.services.dynamodb_service import DynamoDBService
from app.services.kendra_service import KendraService
from app.services.vector_service import VectorService

logger = logging.getLogger(__name__)


class AssistantWorkflow:
    def __init__(
        self,
        settings: Settings,
        kendra: KendraService,
        bedrock: BedrockService,
        vector: VectorService,
        state_store: DynamoDBService,
    ):
        self.settings = settings
        self.kendra = kendra
        self.bedrock = bedrock
        self.vector = vector
        self.state_store = state_store
        self.graph = self._build_graph()

    def _build_graph(self):
        builder = StateGraph(AssistantState)
        builder.add_node("classify", self.classify)
        builder.add_node("retrieve_kendra", self.retrieve_kendra)
        builder.add_node("retrieve_both", self.retrieve_both)
        builder.add_node("merge", self.merge)
        builder.add_node("generate", self.generate)
        builder.add_node("persist", self.persist)

        builder.add_edge(START, "classify")
        builder.add_conditional_edges(
            "classify",
            self.route_after_classification,
            {"documentation": "retrieve_kendra", "incident": "retrieve_both"},
        )
        builder.add_edge("retrieve_kendra", "merge")
        builder.add_edge("retrieve_both", "merge")
        builder.add_edge("merge", "generate")
        builder.add_edge("generate", "persist")
        builder.add_edge("persist", END)
        return builder.compile()

    @staticmethod
    def classify(state: AssistantState) -> AssistantState:
        text = state["question"].lower()
        incident_terms = {
            "failed", "failure", "error", "incident", "not run", "didn't run",
            "did not run", "blocked", "root cause", "resolved",
        }
        return {
            "question_type": (
                "INCIDENT" if any(term in text for term in incident_terms)
                else "DOCUMENTATION"
            )
        }

    @staticmethod
    def route_after_classification(
        state: AssistantState,
    ) -> Literal["documentation", "incident"]:
        return "incident" if state["question_type"] == "INCIDENT" else "documentation"

    def retrieve_kendra(self, state: AssistantState) -> AssistantState:
        return {
            "kendra_results": self.kendra.retrieve(
                state["question"], state.get("groups", []), state.get("filters", {})
            ),
            "vector_results": [],
        }

    def retrieve_both(self, state: AssistantState) -> AssistantState:
        return {
            "kendra_results": self.kendra.retrieve(
                state["question"], state.get("groups", []), state.get("filters", {})
            ),
            "vector_results": self.vector.search(
                state["question"], state.get("filters", {})
            ),
        }

    @staticmethod
    def merge(state: AssistantState) -> AssistantState:
        combined = state.get("kendra_results", []) + state.get("vector_results", [])
        deduplicated: dict[str, Source] = {}
        for source in combined:
            key = f"{source.title.lower()}|{(source.uri or '').lower()}"
            existing = deduplicated.get(key)
            if existing is None or (source.score or 0) > (existing.score or 0):
                deduplicated[key] = source
        sources = sorted(
            deduplicated.values(), key=lambda item: item.score or 0, reverse=True
        )[:8]
        warnings: list[str] = []
        if not sources:
            warnings.append("No relevant evidence was retrieved.")
        elif all((source.score or 0) < 0.5 for source in sources):
            warnings.append("Retrieved evidence has low relevance.")
        return {"sources": sources, "warnings": warnings}

    def generate(self, state: AssistantState) -> AssistantState:
        sources = state.get("sources", [])
        return {
            "answer": self.bedrock.generate(state["question"], sources),
            "confidence": self._confidence(sources),
        }

    def persist(self, state: AssistantState) -> AssistantState:
        try:
            self.state_store.save_exchange(
                request_id=state["request_id"],
                user_id=state["user_id"],
                session_id=state["session_id"],
                question=state["question"],
                answer=state["answer"],
                confidence=state["confidence"],
            )
        except Exception:
            logger.exception("Failed to persist exchange")
            return {"warnings": state.get("warnings", []) + ["State persistence failed."]}
        return {}

    @staticmethod
    def _confidence(sources: list[Source]) -> float:
        if not sources:
            return 0.0
        scores = [source.score for source in sources if source.score is not None]
        if not scores:
            return 0.5
        top = sorted(scores, reverse=True)[:3]
        return round(min(0.99, sum(top) / len(top)), 2)

    def invoke(self, state: AssistantState) -> AssistantState:
        return self.graph.invoke(state)
