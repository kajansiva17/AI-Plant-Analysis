import asyncio
import os
import ssl
from typing import Literal

from google import genai
from google.genai import errors, types
from httpx import TimeoutException, TransportError
from pydantic import ValidationError

from app.config import gemini_api_key, gemini_model
from app.schemas.plant import GeminiAnalysis


class AnalysisServiceError(Exception):
    def __init__(self, category: str):
        super().__init__(category)
        self.category = category


class GeminiImageAnalysis(GeminiAnalysis):
    image_assessment: Literal["plant", "unclear", "not_plant", "possible_mismatch"]


def validate_analysis_response(text: str | None, *, image_expected: bool = False) -> GeminiAnalysis:
    if not text:
        raise AnalysisServiceError("invalid_response")
    try:
        schema = GeminiImageAnalysis if image_expected else GeminiAnalysis
        result = schema.model_validate_json(text)
    except (ValidationError, ValueError) as exc:
        raise AnalysisServiceError("invalid_response") from exc
    if image_expected and result.image_assessment == "not_plant":
        raise AnalysisServiceError("unusable_image")
    return GeminiAnalysis.model_validate(result.model_dump(exclude={"image_assessment"}))


async def analyze_plant(
    plant_name: str, plant_type: str, location: str | None, symptom: str,
    image_bytes: bytes | None = None, image_mime: str | None = None,
) -> GeminiAnalysis:
    key = gemini_api_key()
    if not key:
        raise AnalysisServiceError("unavailable")

    if image_bytes and symptom:
        input_guidance = "Use both the attached plant image and the user's description. Compare visible signs with reported symptoms."
    elif image_bytes:
        input_guidance = "Use the attached plant image to analyze visible symptoms. No written symptom description was provided."
    else:
        input_guidance = "Use only the user's written description. No image was provided; do not claim to have inspected one."

    prompt = f"""You are an educational plant care assistant helping home gardeners and farmers.
{input_guidance}

Plant Name: {plant_name}
Plant Type: {plant_type}
Location: {location if location else 'Location information was not provided.'}
Reported Symptoms: {symptom if symptom else 'No written description provided.'}

Provide a short, clear, cautious educational plant health analysis. Include a possible issue, a short explanation, exactly three simple care suggestions, and when expert agricultural advice may be needed.
Do not claim a guaranteed diagnosis. Do not invent observations or test results. Explain uncertainty where appropriate; multiple causes may produce similar symptoms. Provide safe, practical plant care advice. Avoid hazardous chemicals and exact pesticide dosages. Recommend agricultural expert advice for severe, spreading, or persistent symptoms. Keep the language simple and understandable.
If an image is provided, set image_assessment to plant, unclear, not_plant, or possible_mismatch. Inspect leaf color, spots, lesions, curling, wilting, holes, fungal-looking growth, pest damage, and stress only where visible. A healthy-looking plant may have no clear issue; do not force a disease. If the image is blurry or too poor to assess, use unclear, explain the limitation, and recommend a clearer image without inventing a disease. If no recognizable plant or relevant plant material is visible, use not_plant and do not invent a diagnosis. If the visible plant seems inconsistent with the selected plant, use possible_mismatch, explain the uncertainty, and ask the user to verify the selected plant. Never assert a species mismatch from an ambiguous image."""

    try:
        # On Windows, use the system trust store and a direct connection. The
        # inherited proxy settings can break the Gemini HTTPS response stream.
        http_options = (
            types.HttpOptions(async_client_args={"verify": ssl.create_default_context(), "trust_env": False})
            if os.name == "nt"
            else None
        )
        async with genai.Client(api_key=key, http_options=http_options).aio as client:
            response = await asyncio.wait_for(
                client.models.generate_content(
                    model=gemini_model(),
                    contents=[prompt, types.Part.from_bytes(data=image_bytes, mime_type=image_mime)] if image_bytes else prompt,
                    config=types.GenerateContentConfig(
                        response_mime_type="application/json",
                        response_schema=GeminiImageAnalysis if image_bytes else GeminiAnalysis,
                    ),
                ),
                timeout=30,
            )
        return validate_analysis_response(response.text, image_expected=bool(image_bytes))
    except AnalysisServiceError:
        raise
    except (asyncio.TimeoutError, TimeoutException) as exc:
        raise AnalysisServiceError("timeout") from exc
    except errors.APIError as exc:
        if exc.code == 429:
            category = "rate_limit"
        elif exc.code in (401, 403):
            category = "unavailable"
        else:
            category = "upstream"
        raise AnalysisServiceError(category) from exc
    except TransportError as exc:
        raise AnalysisServiceError("unavailable") from exc
    except Exception as exc:
        raise AnalysisServiceError("unavailable") from exc
