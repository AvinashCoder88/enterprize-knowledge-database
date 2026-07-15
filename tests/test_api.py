from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health() -> None:
    response = client.get("/health/ready")
    assert response.status_code == 200
    assert response.json()["mode"] == "mock"


def test_chat_returns_sources() -> None:
    response = client.post(
        "/api/v1/chat",
        json={
            "user_id": "test-user",
            "session_id": "test-session",
            "question": "Why did the reconciliation job fail?",
        },
    )
    assert response.status_code == 200
    payload = response.json()
    assert payload["question_type"] == "INCIDENT"
    assert payload["answer"]
    assert payload["sources"]


def test_validation() -> None:
    response = client.post(
        "/api/v1/chat",
        json={"user_id": "", "session_id": "s", "question": "x"},
    )
    assert response.status_code == 422
