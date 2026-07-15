# Enterprise Knowledge and Incident Assistant

Production-oriented RAG starter using Amazon S3, Amazon Kendra, Amazon Bedrock with Claude Sonnet, LangGraph, PostgreSQL with pgvector, DynamoDB, FastAPI, Jenkins, SonarQube, Snyk, Docker, and Terraform.

## Architecture

```text
Client
  |
FastAPI
  |
LangGraph
  |---- Amazon Kendra ---- S3 documents
  |---- pgvector --------- historical incidents
  |---- DynamoDB --------- session and audit state
  |
Amazon Bedrock / Claude Sonnet
```

Kendra and pgvector deliberately have separate responsibilities:

- Kendra: official runbooks, policies, architecture documents, and SOPs
- pgvector: historical incidents, tickets, resolutions, and feedback

## Local quick start

### Requirements

- Python 3.11 or 3.12
- Docker Desktop, optional
- AWS CLI only for AWS mode

### Run without AWS

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -e ".[dev]"
cp .env.example .env
uvicorn app.main:app --reload --port 8000
```

Open Swagger UI at `http://localhost:8000/docs`.

Test the API:

```bash
curl -X POST http://localhost:8000/api/v1/chat \
  -H "Content-Type: application/json" \
  -d '{
    "user_id": "demo-user",
    "session_id": "demo-session",
    "question": "Why did the reconciliation pipeline fail?"
  }'
```

The default `APP_MODE=mock` requires no AWS account.

## Local pgvector

```bash
docker compose up -d postgres
python scripts/init_db.py
python scripts/seed_incidents.py
```

Then set:

```env
ENABLE_VECTOR_SEARCH=true
DATABASE_URL=postgresql+psycopg://app:app@localhost:5432/knowledge
```

## Tests

```bash
pytest
ruff check .
mypy app
```

## AWS mode

Set:

```env
APP_MODE=aws
AWS_REGION=us-east-1
KENDRA_INDEX_ID=your-index-id
KENDRA_DATA_SOURCE_ID=your-data-source-id
BEDROCK_CHAT_MODEL_ID=your-enabled-claude-sonnet-model-or-inference-profile-id
BEDROCK_EMBEDDING_MODEL_ID=amazon.titan-embed-text-v2:0
DYNAMODB_TABLE_NAME=enterprise-assistant
ENABLE_DYNAMODB=true
DATABASE_URL=postgresql+psycopg://user:password@host:5432/database
ENABLE_VECTOR_SEARCH=true
```

Model IDs and availability differ by region and account. Copy the exact model or inference profile ID from Amazon Bedrock.

Use IAM roles in AWS. Never place long-lived AWS keys in source control.

## Terraform

```bash
cd infrastructure/terraform/environments/dev
terraform init
terraform plan
terraform apply
```

The starter creates:

- encrypted S3 document bucket
- DynamoDB state table
- ECR repository
- CloudWatch log group
- ECS cluster
- Kendra index and S3 data source
- IAM roles and policies

The repository intentionally leaves networking, load balancing, ECS task definitions, Cognito, WAF, RDS sizing, backups, and production KMS design for environment-specific configuration.

## Ingestion

```bash
python ingestion/upload_documents.py ./sample_documents
python ingestion/sync_kendra.py
```

## Security notes

- Verify identity and group membership before passing Kendra `UserContext`.
- Never trust user-supplied authorization groups.
- Restrict S3, Kendra, Bedrock, DynamoDB, and database permissions.
- Store secrets in AWS Secrets Manager.
- Run RDS in private subnets.
- Treat retrieved text as untrusted content.
- Require approval before adding tools that change production systems.
- Maintain a reviewed evaluation set for retrieval and answer quality.
