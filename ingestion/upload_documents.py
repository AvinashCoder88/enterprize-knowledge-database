import argparse
from pathlib import Path

from app.core.config import get_settings
from app.services.aws_clients import s3_client

ALLOWED_SUFFIXES = {".pdf", ".doc", ".docx", ".ppt", ".pptx", ".txt", ".html", ".md"}


def upload(directory: Path) -> None:
    settings = get_settings()
    if not settings.document_bucket_name:
        raise RuntimeError("DOCUMENT_BUCKET_NAME is required")
    for path in directory.rglob("*"):
        if not path.is_file() or path.suffix.lower() not in ALLOWED_SUFFIXES:
            continue
        relative = path.relative_to(directory).as_posix()
        key = f"{settings.document_prefix.rstrip('/')}/{relative}"
        s3_client().upload_file(str(path), settings.document_bucket_name, key)
        print(f"Uploaded s3://{settings.document_bucket_name}/{key}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("directory", type=Path)
    upload(parser.parse_args().directory)
