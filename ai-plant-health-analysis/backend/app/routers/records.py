from fastapi import APIRouter, Depends, HTTPException, Response, status
from fastapi.responses import FileResponse
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from app.database import get_db
from app import image_storage
from app.models import Person, Plant, PlantCheck
from app.schemas.records import PersonInput, PersonOutput, PersonDetailsOutput, PlantInput, PlantOutput, PlantCheckInput, PlantCheckOutput, PlantDetailsOutput


router = APIRouter(prefix="/api", tags=["records"])


def find_or_404(db: Session, model, record_id: int):
    record = db.get(model, record_id)
    if record is None:
        raise HTTPException(status_code=404, detail="Record not found")
    return record


def save(db: Session, record):
    try:
        db.add(record)
        db.commit()
        db.refresh(record)
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="Record conflicts with an existing record") from exc
    return record


@router.get("/people", response_model=list[PersonOutput])
def list_people(db: Session = Depends(get_db)):
    return db.scalars(select(Person).options(selectinload(Person.plants)).order_by(Person.id.desc())).all()


@router.post("/people", response_model=PersonOutput, status_code=201)
def create_person(payload: PersonInput, db: Session = Depends(get_db)):
    return save(db, Person(**payload.model_dump(), email_key=str(payload.email).casefold()))


@router.get("/people/{person_id}", response_model=PersonDetailsOutput)
def get_person(person_id: int, db: Session = Depends(get_db)):
    person = db.scalar(select(Person).where(Person.id == person_id).options(selectinload(Person.plants).selectinload(Plant.person)))
    if person is None:
        raise HTTPException(status_code=404, detail="Record not found")
    return person


@router.get("/people/{person_id}/plants", response_model=list[PlantOutput])
def list_person_plants(person_id: int, db: Session = Depends(get_db)):
    find_or_404(db, Person, person_id)
    return db.scalars(select(Plant).where(Plant.person_id == person_id).options(selectinload(Plant.person)).order_by(Plant.id.desc())).all()


@router.put("/people/{person_id}", response_model=PersonOutput)
def update_person(person_id: int, payload: PersonInput, db: Session = Depends(get_db)):
    person = find_or_404(db, Person, person_id)
    person.name, person.email, person.email_key = payload.name, str(payload.email), str(payload.email).casefold()
    return save(db, person)


@router.delete("/people/{person_id}", status_code=204)
def delete_person(person_id: int, db: Session = Depends(get_db)):
    person = find_or_404(db, Person, person_id)
    if db.scalar(select(Plant.id).where(Plant.person_id == person_id).limit(1)) is not None:
        raise HTTPException(status_code=409, detail="Reassign this person's plants before deleting them")
    db.delete(person)
    db.commit()
    return Response(status_code=204)


def ensure_person(db: Session, person_id: int):
    find_or_404(db, Person, person_id)


@router.get("/plants", response_model=list[PlantOutput])
def list_plants(person_id: int | None = None, db: Session = Depends(get_db)):
    query = select(Plant).options(selectinload(Plant.person))
    if person_id is not None:
        find_or_404(db, Person, person_id)
        query = query.where(Plant.person_id == person_id)
    return db.scalars(query.order_by(Plant.id.desc())).all()


@router.post("/plants", response_model=PlantOutput, status_code=201)
def create_plant(payload: PlantInput, db: Session = Depends(get_db)):
    ensure_person(db, payload.person_id)
    return save(db, Plant(**payload.model_dump()))


@router.get("/plants/{plant_id}", response_model=PlantDetailsOutput)
def get_plant(plant_id: int, db: Session = Depends(get_db)):
    plant = db.scalar(select(Plant).where(Plant.id == plant_id).options(selectinload(Plant.person), selectinload(Plant.checks)))
    if plant is None:
        raise HTTPException(status_code=404, detail="Record not found")
    return plant


@router.get("/plants/{plant_id}/checks", response_model=list[PlantCheckOutput])
def list_plant_checks_for_plant(plant_id: int, db: Session = Depends(get_db)):
    find_or_404(db, Plant, plant_id)
    return db.scalars(select(PlantCheck).where(PlantCheck.plant_id == plant_id).order_by(PlantCheck.id.desc())).all()


@router.put("/plants/{plant_id}", response_model=PlantOutput)
def update_plant(plant_id: int, payload: PlantInput, db: Session = Depends(get_db)):
    plant = find_or_404(db, Plant, plant_id)
    ensure_person(db, payload.person_id)
    for key, value in payload.model_dump().items():
        setattr(plant, key, value)
    return save(db, plant)


@router.delete("/plants/{plant_id}", status_code=204)
def delete_plant(plant_id: int, db: Session = Depends(get_db)):
    db.delete(find_or_404(db, Plant, plant_id))
    db.commit()
    return Response(status_code=204)


@router.get("/plant-checks", response_model=list[PlantCheckOutput])
def list_plant_checks(plant_id: int | None = None, db: Session = Depends(get_db)):
    query = select(PlantCheck)
    if plant_id is not None:
        query = query.where(PlantCheck.plant_id == plant_id)
    return db.scalars(query.order_by(PlantCheck.id.desc())).all()


@router.get("/plant-checks/{check_id}", response_model=PlantCheckOutput)
def get_plant_check(check_id: int, db: Session = Depends(get_db)):
    return find_or_404(db, PlantCheck, check_id)


@router.get("/plant-checks/{check_id}/image")
def get_plant_check_image(check_id: int, db: Session = Depends(get_db)):
    check = find_or_404(db, PlantCheck, check_id)
    path = image_storage.image_file(check.image_path) if check.image_path else None
    if path is None:
        raise HTTPException(status_code=404, detail="Image not found")
    media_type = {".jpg": "image/jpeg", ".png": "image/png", ".webp": "image/webp"}[path.suffix]
    return FileResponse(path, media_type=media_type)


@router.put("/plant-checks/{check_id}", response_model=PlantCheckOutput)
def update_plant_check(check_id: int, payload: PlantCheckInput, db: Session = Depends(get_db)):
    check = find_or_404(db, PlantCheck, check_id)
    if not payload.symptom and not check.image_path:
        raise HTTPException(status_code=422, detail="Please upload a plant image or describe your plant problem.")
    if payload.plant_id is not None:
        find_or_404(db, Plant, payload.plant_id)
    for key, value in payload.model_dump().items():
        setattr(check, key, value)
    return save(db, check)


@router.delete("/plant-checks/{check_id}", status_code=204)
def delete_plant_check(check_id: int, db: Session = Depends(get_db)):
    check = find_or_404(db, PlantCheck, check_id)
    image_path = check.image_path
    db.delete(check)
    db.commit()
    if image_path:
        path = image_storage.image_file(image_path)
        if path:
            path.unlink(missing_ok=True)
    return Response(status_code=204)
