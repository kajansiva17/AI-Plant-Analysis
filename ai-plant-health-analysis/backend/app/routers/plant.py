from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database import get_db
from app import image_storage
from app.models import Plant, PlantCheck
from app.schemas.plant import PlantAnalysisRequest, PlantAnalysisResponse
from app.services.gemini_service import AnalysisServiceError, analyze_plant


router = APIRouter(prefix="/api", tags=["plant analysis"])
DISCLAIMER = "This AI analysis is for educational purposes only and is not a confirmed plant disease diagnosis."
ALLOWED_IMAGE_TYPES = {"image/jpeg", "image/png", "image/webp"}
MAX_IMAGE_BYTES = 10 * 1024 * 1024


def matches_image_type(data: bytes, mime_type: str) -> bool:
    return (
        (mime_type == "image/png" and data.startswith(b"\x89PNG\r\n\x1a\n"))
        or (mime_type == "image/jpeg" and data.startswith(b"\xff\xd8\xff"))
        or (mime_type == "image/webp" and data.startswith(b"RIFF") and data[8:12] == b"WEBP")
    )
ANALYSIS_ERRORS = {
    "invalid_response": (status.HTTP_502_BAD_GATEWAY, "Plant analysis returned an invalid response. Please try again."),
    "upstream": (status.HTTP_502_BAD_GATEWAY, "Plant analysis is temporarily unavailable. Please try again later."),
    "timeout": (status.HTTP_504_GATEWAY_TIMEOUT, "Plant analysis timed out. Please try again."),
    "rate_limit": (status.HTTP_429_TOO_MANY_REQUESTS, "Plant analysis is busy. Please try again later."),
}


@router.post("/analyze", response_model=PlantAnalysisResponse)
async def analyze(request: PlantAnalysisRequest, db: Session = Depends(get_db)) -> PlantAnalysisResponse:
    plant = db.get(Plant, request.plant_id) if request.plant_id is not None else None
    if request.plant_id is not None and plant is None:
        raise HTTPException(status_code=404, detail="Plant not found")
    return await analyze_and_save(
        db, plant, plant.name if plant else request.plant_name,
        plant.type if plant else request.plant_type,
        plant.location if plant else request.location, request.symptom,
    )


@router.post("/plant-checks/analyze", response_model=PlantAnalysisResponse)
async def analyze_saved_plant(
    plant_id: int = Form(gt=0), symptom: str | None = Form(default=None),
    image: UploadFile | None = File(default=None), db: Session = Depends(get_db),
) -> PlantAnalysisResponse:
    plant = db.get(Plant, plant_id)
    if plant is None:
        raise HTTPException(status_code=404, detail="Plant not found")
    symptom = (symptom or "").strip()
    if len(symptom) > 2000:
        raise HTTPException(status_code=422, detail="Use 2,000 characters or fewer")
    if image is None and not symptom:
        raise HTTPException(status_code=422, detail="Please upload a plant image or describe your plant problem.")
    image_bytes = None
    if image is not None:
        if image.content_type not in ALLOWED_IMAGE_TYPES:
            raise HTTPException(status_code=415, detail="Use a JPEG, PNG, or WebP image")
        image_bytes = await image.read(MAX_IMAGE_BYTES + 1)
        if not image_bytes:
            raise HTTPException(status_code=422, detail="Image is empty")
        if len(image_bytes) > MAX_IMAGE_BYTES:
            raise HTTPException(status_code=413, detail="Image must be 10 MB or smaller")
        if not matches_image_type(image_bytes, image.content_type):
            raise HTTPException(status_code=422, detail="Image content does not match its file type")
    return await analyze_and_save(db, plant, plant.name, plant.type, plant.location, symptom, image_bytes, image.content_type if image else None)


async def analyze_and_save(
    db: Session, plant: Plant | None, plant_name: str, plant_type: str,
    location: str | None, symptom: str,
    image_bytes: bytes | None = None, image_mime: str | None = None,
) -> PlantAnalysisResponse:
    try:
        analysis = await analyze_plant(plant_name, plant_type, location, symptom, image_bytes, image_mime)
    except AnalysisServiceError as exc:
        error_status, message = ANALYSIS_ERRORS.get(
            exc.category,
            (status.HTTP_503_SERVICE_UNAVAILABLE, "Plant analysis is temporarily unavailable. Please try again later."),
        )
        raise HTTPException(
            status_code=error_status,
            detail=message,
        ) from exc

    check_id = None
    if plant is not None:
        image_path = None
        if image_bytes is not None and image_mime is not None:
            try:
                image_path = image_storage.save_image(image_bytes, image_mime)
            except OSError as exc:
                raise HTTPException(status_code=503, detail="Could not save the plant image. Please try again.") from exc
        check = PlantCheck(
            plant_id=plant.id,
            plant_name=plant_name,
            plant_type=plant_type,
            location=location,
            symptom=symptom,
            image_path=image_path,
            **analysis.model_dump(),
        )
        try:
            db.add(check)
            db.commit()
            db.refresh(check)
        except Exception as exc:
            db.rollback()
            if image_path:
                (image_storage.UPLOAD_DIR / image_path).unlink(missing_ok=True)
            if isinstance(exc, IntegrityError):
                raise HTTPException(status_code=409, detail="Plant changed while analysis was running. Please try again.") from exc
            raise
        check_id = check.id

    return PlantAnalysisResponse(
        check_id=check_id,
        plant_name=plant_name,
        plant_type=plant_type,
        location=location,
        **analysis.model_dump(),
        disclaimer=DISCLAIMER,
    )
