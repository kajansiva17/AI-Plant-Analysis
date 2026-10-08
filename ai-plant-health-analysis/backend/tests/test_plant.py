from unittest.mock import AsyncMock

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.schemas.plant import GeminiAnalysis, PlantAnalysisResponse
from app.services.gemini_service import AnalysisServiceError


client = TestClient(app)
VALID = {"plant_name": "Tomato", "plant_type": "Vegetable", "location": "Jaffna", "symptom": "Yellow and curling lower leaves"}
ANALYSIS = GeminiAnalysis(
    possible_issue="Possible watering stress",
    explanation="Yellow leaves can have several causes, including watering stress.",
    care_suggestions=["Check soil moisture.", "Water only when needed.", "Watch for changes over several days."],
    expert_advice="Ask a local agricultural expert if symptoms spread or persist.",
)


@pytest.fixture(autouse=True)
def mock_gemini(monkeypatch):
    mock = AsyncMock(return_value=ANALYSIS)
    monkeypatch.setattr("app.routers.plant.analyze_plant", mock)
    return mock


def test_health():
    assert client.get("/health").json() == {"status": "ok"}


def test_valid_request_and_structured_response(mock_gemini):
    response = client.post("/api/analyze", json=VALID)
    assert response.status_code == 200
    result = PlantAnalysisResponse.model_validate(response.json())
    assert result.plant_name == "Tomato"
    assert len(result.care_suggestions) == 3
    assert "educational purposes" in result.disclaimer
    mock_gemini.assert_awaited_once()


@pytest.mark.parametrize("field", ["plant_name", "plant_type", "symptom"])
def test_missing_required_field(field, mock_gemini):
    body = VALID.copy()
    del body[field]
    assert client.post("/api/analyze", json=body).status_code == 422
    mock_gemini.assert_not_awaited()


def test_optional_location_omitted(mock_gemini):
    body = VALID.copy()
    del body["location"]
    response = client.post("/api/analyze", json=body)
    assert response.status_code == 200
    assert response.json()["location"] is None
    assert mock_gemini.await_args.args[2] is None


@pytest.mark.parametrize("value", ["", "   "])
@pytest.mark.parametrize("field", ["plant_name", "plant_type", "symptom"])
def test_empty_and_whitespace_required(field, value, mock_gemini):
    assert client.post("/api/analyze", json={**VALID, field: value}).status_code == 422
    mock_gemini.assert_not_awaited()


def test_trims_input_and_blank_optional_location(mock_gemini):
    body = {**VALID, "plant_name": "  Tomato  ", "location": "   "}
    response = client.post("/api/analyze", json=body)
    assert response.status_code == 200
    assert response.json()["plant_name"] == "Tomato"
    assert response.json()["location"] is None


@pytest.mark.parametrize("body", [[], "hello", {"plant_name": 123, "plant_type": "Vegetable", "symptom": "spots"}])
def test_invalid_body(body, mock_gemini):
    assert client.post("/api/analyze", json=body).status_code == 422
    mock_gemini.assert_not_awaited()


def test_gemini_failure_is_safe(mock_gemini):
    mock_gemini.side_effect = AnalysisServiceError("secret upstream detail")
    response = client.post("/api/analyze", json=VALID)
    assert response.status_code == 503
    assert "secret" not in response.text
