from functools import lru_cache
from typing import Any

import boto3

from app.core.config import get_settings


@lru_cache
def kendra_client() -> Any:
    settings = get_settings()
    return boto3.client("kendra", region_name=settings.aws_region)


@lru_cache
def bedrock_runtime_client() -> Any:
    settings = get_settings()
    return boto3.client("bedrock-runtime", region_name=settings.aws_region)


@lru_cache
def dynamodb_resource() -> Any:
    settings = get_settings()
    return boto3.resource("dynamodb", region_name=settings.aws_region)


@lru_cache
def s3_client() -> Any:
    settings = get_settings()
    return boto3.client("s3", region_name=settings.aws_region)
