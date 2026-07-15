from app.core.config import get_settings
from app.services.aws_clients import kendra_client

settings = get_settings()
if not settings.kendra_index_id or not settings.kendra_data_source_id:
    raise RuntimeError("KENDRA_INDEX_ID and KENDRA_DATA_SOURCE_ID are required")

response = kendra_client().start_data_source_sync_job(
    Id=settings.kendra_data_source_id,
    IndexId=settings.kendra_index_id,
)
print(f"Started Kendra sync. ExecutionId={response['ExecutionId']}")
