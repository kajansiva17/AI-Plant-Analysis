from fastapi import APIRouter, HTTPException, status

from app.schemas.plant import PlantAnalysisRequest, PlantAnalysisResponse
from app.services.gemini_service import AnalysisServiceError, analyze_plant


router = APIRouter(prefix="/api", tags=["plant analysis"])
DISCLAIMER = "This AI analysis is for educational purposes only and is not a confirmed plant disease diagnosis."


@router.post("/analyze", response_model=PlantAnalysisResponse)
async def analyze(request: PlantAnalysisRequest) -> PlantAnalysisResponse:
    try:
        analysis = await analyze_plant(request.plant_name, request.plant_type, request.location, request.symptom)
    except AnalysisServiceError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Plant analysis is temporarily unavailable. Please try again later.",
        ) from exc

    return PlantAnalysisResponse(
        plant_name=request.plant_name,
        plant_type=request.plant_type,
        location=request.location,
        **analysis.model_dump(),
        disclaimer=DISCLAIMER,
    )
