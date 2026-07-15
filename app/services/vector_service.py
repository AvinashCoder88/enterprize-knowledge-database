from datetime import datetime
from typing import Any

from pgvector.sqlalchemy import Vector
from sqlalchemy import DateTime, String, Text, create_engine, select
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column

from app.core.config import Settings
from app.models.api import Source
from app.services.bedrock_service import BedrockService


class Base(DeclarativeBase):
    pass


class Incident(Base):
    __tablename__ = "incidents"

    id: Mapped[str] = mapped_column(String(128), primary_key=True)
    title: Mapped[str] = mapped_column(String(500))
    description: Mapped[str] = mapped_column(Text)
    resolution: Mapped[str] = mapped_column(Text)
    application: Mapped[str | None] = mapped_column(String(100), nullable=True)
    environment: Mapped[str | None] = mapped_column(String(50), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    embedding: Mapped[Any] = mapped_column(Vector(1024))


class VectorService:
    def __init__(self, settings: Settings, bedrock: BedrockService):
        self.settings = settings
        self.bedrock = bedrock
        self.engine = (
            create_engine(settings.database_url, pool_pre_ping=True)
            if settings.enable_vector_search
            else None
        )

    def search(self, question: str, filters: dict[str, Any]) -> list[Source]:
        if not self.settings.enable_vector_search or self.engine is None:
            return []

        embedding = self.bedrock.embed(question)
        distance = Incident.embedding.cosine_distance(embedding)
        stmt = select(Incident, distance.label("distance"))
        if filters.get("application"):
            stmt = stmt.where(Incident.application == filters["application"])
        if filters.get("environment"):
            stmt = stmt.where(Incident.environment == filters["environment"])
        stmt = stmt.order_by(distance).limit(self.settings.vector_result_limit)

        with Session(self.engine) as session:
            rows = session.execute(stmt).all()

        return [
            Source(
                source_id=incident.id,
                title=incident.title,
                excerpt=f"Incident: {incident.description}\nResolution: {incident.resolution}",
                uri=f"incident://{incident.id}",
                score=max(0.0, 1.0 - float(row_distance)),
                source_type="pgvector",
                metadata={
                    "application": incident.application,
                    "environment": incident.environment,
                },
            )
            for incident, row_distance in rows
        ]
