import asyncio
import json
from types import SimpleNamespace

import pytest
from google.genai import errors
from httpx import ReadError

from app.services import gemini_service
from app.services.gemini_service import AnalysisServiceError, validate_analysis_response


VALID_ANALYSIS = {
    "possible_issue": "Possible watering stress",
    "explanation": "The symptoms could have several causes.",
    "care_suggestions": ["Check soil moisture.", "Review watering.", "Watch new growth."],
    "expert_advice": "Ask an expert if symptoms spread.",
}


@pytest.mark.parametrize("text", [None, "", "not JSON", "{}", json.dumps({**VALID_ANALYSIS, "care_suggestions": "water"})])
def test_invalid_gemini_responses_are_rejected(text):
    with pytest.raises(AnalysisServiceError) as error:
        validate_analysis_response(text)
    assert error.value.category == "invalid_response"


def test_valid_gemini_json_is_validated():
    result = validate_analysis_response(json.dumps(VALID_ANALYSIS))
    assert result.care_suggestions == VALID_ANALYSIS["care_suggestions"]


@pytest.mark.parametrize("outcome, expected", [
    (errors.APIError(401, {"error": {"message": "bad key"}}), "unavailable"),
    (errors.APIError(429, {"error": {"message": "quota"}}), "rate_limit"),
    (errors.APIError(500, {"error": {"message": "upstream"}}), "upstream"),
    (ReadError("connection closed"), "unavailable"),
    (asyncio.TimeoutError(), "timeout"),
])
def test_gemini_failures_are_classified_without_exposing_details(monkeypatch, outcome, expected):
    class FakeAio:
        async def __aenter__(self):
            return SimpleNamespace(models=self)

        async def __aexit__(self, *_):
            return None

        async def generate_content(self, **_):
            raise outcome

    monkeypatch.setattr(gemini_service, "gemini_api_key", lambda: "test-key")
    monkeypatch.setattr(gemini_service, "gemini_model", lambda: "test-model")
    monkeypatch.setattr(gemini_service.genai, "Client", lambda **_: SimpleNamespace(aio=FakeAio()))
    with pytest.raises(AnalysisServiceError) as error:
        asyncio.run(gemini_service.analyze_plant("Tomato", "Vegetable", None, "Yellow leaves"))
    assert error.value.category == expected
    assert "bad key" not in str(error.value)


@pytest.mark.parametrize("symptom,image,expected", [
    ("", b"image", "No written symptom description was provided."),
    ("Yellow leaves", None, "No image was provided; do not claim to have inspected one."),
    ("Yellow leaves", b"image", "Use both the attached plant image and the user's description."),
])
def test_gemini_receives_the_available_inputs(monkeypatch, symptom, image, expected):
    captured = {}
    response = {**VALID_ANALYSIS, "image_assessment": "plant"} if image else VALID_ANALYSIS

    class FakeAio:
        async def __aenter__(self):
            return SimpleNamespace(models=self)

        async def __aexit__(self, *_):
            return None

        async def generate_content(self, **kwargs):
            captured.update(kwargs)
            return SimpleNamespace(text=json.dumps(response))

    monkeypatch.setattr(gemini_service, "gemini_api_key", lambda: "test-key")
    monkeypatch.setattr(gemini_service, "gemini_model", lambda: "test-model")
    monkeypatch.setattr(gemini_service.genai, "Client", lambda **_: SimpleNamespace(aio=FakeAio()))
    result = asyncio.run(gemini_service.analyze_plant("Rose", "Flower", None, symptom, image, "image/png" if image else None))
    contents = captured["contents"]
    prompt = contents[0] if isinstance(contents, list) else contents
    assert expected in prompt
    assert isinstance(contents, list) == bool(image)
    if image:
        for guidance in ("healthy-looking plant", "blurry", "recognizable plant", "inconsistent with the selected plant"):
            assert guidance in prompt
    assert result.care_suggestions == VALID_ANALYSIS["care_suggestions"]


@pytest.mark.parametrize("assessment,expected", [
    ("plant", None), ("unclear", None), ("possible_mismatch", None), ("not_plant", "unusable_image"),
])
def test_image_assessment_classification(assessment, expected):
    response = json.dumps({**VALID_ANALYSIS, "image_assessment": assessment})
    if expected:
        with pytest.raises(AnalysisServiceError) as error:
            validate_analysis_response(response, image_expected=True)
        assert error.value.category == expected
    else:
        assert validate_analysis_response(response, image_expected=True).possible_issue == VALID_ANALYSIS["possible_issue"]


def test_image_response_requires_assessment():
    with pytest.raises(AnalysisServiceError) as error:
        validate_analysis_response(json.dumps(VALID_ANALYSIS), image_expected=True)
    assert error.value.category == "invalid_response"
