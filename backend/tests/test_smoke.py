import os

from fastapi.testclient import TestClient

os.environ.setdefault("LLM_MODE", "mock")

from app.main import app  # noqa: E402


client = TestClient(app)


def test_health_returns_ok() -> None:
    response = client.get("/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"


def test_chat_returns_structured_response() -> None:
    response = client.post("/chat", json={"question": "What is the PTO policy?", "company": "ALL"})
    assert response.status_code == 200
    body = response.json()
    assert isinstance(body["answer"], str)
    assert isinstance(body["sources"], list)

