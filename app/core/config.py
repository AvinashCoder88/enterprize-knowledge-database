from functools import lru_cache
from typing import Literal

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore", case_sensitive=False)

    app_name: str = "Enterprise Knowledge Assistant"
    app_env: str = "local"
    app_mode: Literal["mock", "aws"] = "mock"
    log_level: str = "INFO"

    aws_region: str = "us-east-1"
    kendra_index_id: str = ""
    kendra_data_source_id: str = ""
    kendra_page_size: int = Field(default=5, ge=1, le=100)
    document_bucket_name: str = ""
    document_prefix: str = "documents/"

    bedrock_chat_model_id: str = ""
    bedrock_embedding_model_id: str = "amazon.titan-embed-text-v2:0"
    bedrock_max_tokens: int = Field(default=1200, ge=100, le=8192)
    bedrock_temperature: float = Field(default=0.1, ge=0, le=1)

    dynamodb_table_name: str = "enterprise-assistant"
    enable_dynamodb: bool = False

    database_url: str = "postgresql+psycopg://app:app@localhost:5432/knowledge"
    enable_vector_search: bool = False
    vector_dimension: int = Field(default=1024, ge=1)
    vector_result_limit: int = Field(default=5, ge=1, le=50)

    max_question_length: int = Field(default=4000, ge=100, le=20000)
    request_timeout_seconds: int = Field(default=30, ge=1, le=300)
    cors_origins: list[str] = ["http://localhost:3000", "http://localhost:8501"]

    @field_validator("cors_origins", mode="before")
    @classmethod
    def parse_origins(cls, value: object) -> object:
        if isinstance(value, str):
            return [part.strip() for part in value.split(",") if part.strip()]
        return value

    def validate_aws_runtime(self) -> None:
        if self.app_mode != "aws":
            return
        missing: list[str] = []
        if not self.kendra_index_id:
            missing.append("KENDRA_INDEX_ID")
        if not self.bedrock_chat_model_id:
            missing.append("BEDROCK_CHAT_MODEL_ID")
        if missing:
            raise RuntimeError(f"Missing required AWS configuration: {', '.join(missing)}")


@lru_cache
def get_settings() -> Settings:
    return Settings()
