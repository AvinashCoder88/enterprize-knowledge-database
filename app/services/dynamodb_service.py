import logging
from datetime import datetime, timezone
from decimal import Decimal
from typing import Any

from app.core.config import Settings
from app.services.aws_clients import dynamodb_resource

logger = logging.getLogger(__name__)


class DynamoDBService:
    def __init__(self, settings: Settings):
        self.settings = settings

    def _table(self) -> Any:
        return dynamodb_resource().Table(self.settings.dynamodb_table_name)

    def save_exchange(
        self,
        request_id: str,
        user_id: str,
        session_id: str,
        question: str,
        answer: str,
        confidence: float,
    ) -> None:
        if not self.settings.enable_dynamodb:
            return
        timestamp = datetime.now(timezone.utc).isoformat()
        self._table().put_item(
            Item={
                "PK": f"SESSION#{session_id}",
                "SK": f"MESSAGE#{timestamp}#{request_id}",
                "entity_type": "CHAT_EXCHANGE",
                "request_id": request_id,
                "user_id": user_id,
                "question": question,
                "answer": answer,
                "confidence": Decimal(str(confidence)),
                "created_at": timestamp,
            }
        )

    def save_feedback(
        self,
        request_id: str,
        user_id: str,
        rating: int,
        comment: str | None,
    ) -> None:
        if not self.settings.enable_dynamodb:
            return
        timestamp = datetime.now(timezone.utc).isoformat()
        self._table().put_item(
            Item={
                "PK": f"REQUEST#{request_id}",
                "SK": f"FEEDBACK#{timestamp}",
                "entity_type": "FEEDBACK",
                "user_id": user_id,
                "rating": rating,
                "comment": comment or "",
                "created_at": timestamp,
            }
        )
