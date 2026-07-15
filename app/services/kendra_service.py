import hashlib
from typing import Any

from botocore.exceptions import BotoCoreError, ClientError
from tenacity import retry, retry_if_exception_type, stop_after_attempt, wait_exponential

from app.core.config import Settings
from app.models.api import Source
from app.services.aws_clients import kendra_client

MOCK_DOCUMENTS = [
    {
        "title": "Reconciliation Operations Runbook",
        "content": (
            "A reconciliation job may remain blocked when its parent taskflow has not completed, "
            "when the control status is not R, or when a required dependency condition is false. "
            "Check parent status, control-table state, scheduling rules, and the last completed run."
        ),
        "uri": "mock://runbooks/reconciliation",
        "application": "reconciliation",
    },
    {
        "title": "PA3 KPI Support Guide",
        "content": (
            "PA3 KPI failures should be investigated in dependency order. Verify the upstream load, "
            "the Airflow task logs, database permissions, and the SQL step that first failed."
        ),
        "uri": "mock://runbooks/pa3-kpi",
        "application": "pa3-kpi",
    },
]


class KendraService:
    def __init__(self, settings: Settings):
        self.settings = settings

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=0.5, min=0.5, max=4),
        retry=retry_if_exception_type((BotoCoreError, ClientError)),
        reraise=True,
    )
    def retrieve(
        self, question: str, groups: list[str], filters: dict[str, Any]
    ) -> list[Source]:
        if self.settings.app_mode == "mock":
            return self._mock_retrieve(question, filters)

        self.settings.validate_aws_runtime()
        request: dict[str, Any] = {
            "IndexId": self.settings.kendra_index_id,
            "QueryText": question,
            "PageSize": self.settings.kendra_page_size,
        }
        attribute_filter = self._build_attribute_filter(filters)
        if attribute_filter:
            request["AttributeFilter"] = attribute_filter

        # Only pass groups after an authenticated identity layer has verified them.
        if groups:
            request["UserContext"] = {"Groups": groups}

        response = kendra_client().retrieve(**request)
        results: list[Source] = []
        for item in response.get("ResultItems", []):
            title = self._text_value(item.get("DocumentTitle")) or "Untitled"
            content = item.get("Content", "")
            uri = item.get("DocumentURI")
            source_id = item.get("Id") or hashlib.sha256(
                f"{title}|{uri}|{content[:100]}".encode()
            ).hexdigest()[:20]
            results.append(
                Source(
                    source_id=source_id,
                    title=title,
                    excerpt=content,
                    uri=uri,
                    score=self._score(item.get("ScoreAttributes")),
                    source_type="kendra",
                    metadata={"document_attributes": item.get("DocumentAttributes", [])},
                )
            )
        return results

    @staticmethod
    def _text_value(value: Any) -> str | None:
        if isinstance(value, str):
            return value
        if isinstance(value, dict):
            return value.get("Text")
        return None

    @staticmethod
    def _score(attributes: dict[str, Any] | None) -> float | None:
        if not attributes:
            return None
        return {
            "VERY_HIGH": 0.95,
            "HIGH": 0.85,
            "MEDIUM": 0.65,
            "LOW": 0.4,
            "NOT_AVAILABLE": None,
        }.get(attributes.get("ScoreConfidence"))

    @staticmethod
    def _build_attribute_filter(filters: dict[str, Any]) -> dict[str, Any] | None:
        clauses: list[dict[str, Any]] = []
        mapping = {
            "application": "_application",
            "environment": "_environment",
            "document_type": "_document_type",
        }
        for request_key, index_key in mapping.items():
            value = filters.get(request_key)
            if value:
                clauses.append(
                    {"EqualsTo": {"Key": index_key, "Value": {"StringValue": value}}}
                )
        if not clauses:
            return None
        return clauses[0] if len(clauses) == 1 else {"AndAllFilters": clauses}

    def _mock_retrieve(self, question: str, filters: dict[str, Any]) -> list[Source]:
        terms = set(question.lower().split())
        scored: list[tuple[float, int, dict[str, str]]] = []
        for index, document in enumerate(MOCK_DOCUMENTS):
            if filters.get("application") and (
                filters["application"].lower() != document["application"].lower()
            ):
                continue
            haystack = f'{document["title"]} {document["content"]}'.lower()
            overlap = sum(1 for term in terms if term in haystack)
            score = min(0.95, 0.45 + overlap * 0.06)
            scored.append((score, index, document))
        scored.sort(reverse=True)
        return [
            Source(
                source_id=f"mock-kendra-{index}",
                title=document["title"],
                excerpt=document["content"],
                uri=document["uri"],
                score=score,
                source_type="kendra",
            )
            for score, index, document in scored[: self.settings.kendra_page_size]
        ]
