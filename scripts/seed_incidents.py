from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.services.bedrock_service import BedrockService
from app.services.vector_service import Incident

settings = get_settings()
bedrock = BedrockService(settings)
engine = create_engine(settings.database_url)

incidents = [
    {
        "id": "INC-1724",
        "title": "Reconciliation job blocked by parent dependency",
        "description": "The scheduled reconciliation job did not start after the upstream load.",
        "resolution": (
            "The parent taskflow condition was incomplete. After the parent completed and the "
            "control status changed to R, the job moved to P and then S."
        ),
        "application": "reconciliation",
        "environment": "production",
    },
    {
        "id": "INC-1841",
        "title": "PA3 KPI SQL step failed",
        "description": "A KPI pipeline stopped at a database insert step.",
        "resolution": (
            "The team checked the first failing SQL step, corrected the target permission, "
            "validated row counts, and reran from the failed task."
        ),
        "application": "pa3-kpi",
        "environment": "preprod",
    },
]

with Session(engine) as session:
    for item in incidents:
        if session.get(Incident, item["id"]):
            continue
        content = f"{item['title']}\n{item['description']}\n{item['resolution']}"
        session.add(Incident(**item, embedding=bedrock.embed(content)))
    session.commit()

print("Sample incidents inserted.")
