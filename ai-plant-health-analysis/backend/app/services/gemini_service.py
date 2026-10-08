import asyncio
import os
import ssl

from google import genai
from google.genai import types
from pydantic import ValidationError

from app.config import gemini_api_key, gemini_model
from app.schemas.plant import GeminiAnalysis


class AnalysisServiceError(Exception):
    pass


async def analyze_plant(plant_name: str, plant_type: str, location: str | None, symptom: str) -> GeminiAnalysis:
    key = gemini_api_key()
    if not key:
        raise AnalysisServiceError("Gemini is not configured")

    prompt = f"""You are an educational plant care assistant helping home gardeners and farmers.
Analyze the provided plant information and observed symptoms.

Plant Name: {plant_name}
Plant Type: {plant_type}
Location: {location if location else 'Location information was not provided.'}
Observed Symptoms: {symptom}

Provide a short, clear, cautious educational plant health analysis. Include a possible issue, a short explanation, exactly three simple care suggestions, and when expert agricultural advice may be needed.
Do not claim a guaranteed diagnosis. Do not invent observations or test results. Explain uncertainty where appropriate; multiple causes may produce similar symptoms. Provide safe, practical plant care advice. Avoid hazardous chemicals and exact pesticide dosages. Recommend agricultural expert advice for severe, spreading, or persistent symptoms. Keep the language simple and understandable."""

    try:
        # On Windows, the system trust store can include certificates used by
        # local network proxies that are missing from certifi's CA bundle.
        http_options = (
            types.HttpOptions(async_client_args={"verify": ssl.create_default_context()})
            if os.name == "nt"
            else None
        )
        async with genai.Client(api_key=key, http_options=http_options).aio as client:
            response = await asyncio.wait_for(
                client.models.generate_content(
                    model=gemini_model(),
                    contents=prompt,
                    config=types.GenerateContentConfig(
                        response_mime_type="application/json",
                        response_schema=GeminiAnalysis,
                    ),
                ),
                timeout=30,
            )
        if not response.text:
            raise AnalysisServiceError("Empty Gemini response")
        return GeminiAnalysis.model_validate_json(response.text)
    except (ValidationError, ValueError, asyncio.TimeoutError) as exc:
        raise AnalysisServiceError("Invalid or timed out Gemini response") from exc
    except AnalysisServiceError:
        raise
    except Exception as exc:
        raise AnalysisServiceError("Gemini request failed") from exc
