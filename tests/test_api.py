from unittest.mock import MagicMock

import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture
def client():
    mock_service = MagicMock()
    app.state.qa_service = mock_service

    with TestClient(app) as test_client:
        app.state.qa_service = mock_service
        yield test_client


def test_health_endpoint(client):
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_ask_success(client):
    app.state.qa_service.ask.return_value = {
        "question": "How many leave days can I carry over?",
        "answered": True,
        "answer": "Up to 5 days.",
        "citations": [
            {
                "doc_id": "01_annual_leave_policy",
                "section": "5",
                "quote": "Up to 5 unused days may be carried over."
            }
        ],
    }

    response = client.post(
        "/ask",
        json={"question": "How many leave days can I carry over?"},
    )

    assert response.status_code == 200
    assert response.json()["answered"] is True
    assert len(response.json()["citations"]) == 1


def test_ask_refusal(client):
    app.state.qa_service.ask.return_value = {
        "question": "What is the pension contribution?",
        "answered": False,
        "answer": "The policy documents do not contain information about this.",
        "citations": [],
    }

    response = client.post(
        "/ask",
        json={"question": "What is the pension contribution?"},
    )

    assert response.status_code == 200
    assert response.json()["answered"] is False
    assert response.json()["citations"] == []


def test_empty_question(client):
    response = client.post("/ask", json={"question": ""})

    assert response.status_code == 422
    assert "error" in response.json()


def test_missing_question(client):
    response = client.post("/ask", json={})

    assert response.status_code == 422
    assert "error" in response.json()


def test_question_exceeds_maximum_length(client):
    response = client.post(
        "/ask",
        json={"question": "a" * 1001},
    )

    assert response.status_code == 422
    assert "error" in response.json()


def test_internal_error_returns_500(client):
    app.state.qa_service.ask.side_effect = RuntimeError(
        "Simulated provider failure"
    )

    response = client.post(
        "/ask",
        json={"question": "What is the annual leave policy?"},
    )

    assert response.status_code == 500
    assert "error" in response.json()
