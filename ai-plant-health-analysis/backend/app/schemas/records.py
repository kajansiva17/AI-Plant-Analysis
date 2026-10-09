from datetime import datetime
import json

from pydantic import BaseModel, ConfigDict, EmailStr, Field, TypeAdapter, ValidationError, field_validator

from app.schemas.plant import CareSuggestions, GeminiAnalysis, PlantAnalysisRequest


care_suggestions_adapter = TypeAdapter(CareSuggestions)


class PersonInput(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    email: EmailStr

    @field_validator("name", "email", mode="before")
    @classmethod
    def trim(cls, value):
        return value.strip() if isinstance(value, str) else value


class PersonOutput(PersonInput):
    model_config = ConfigDict(from_attributes=True)
    id: int
    plant_count: int


class PlantFields(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    type: str = Field(min_length=1, max_length=50)
    location: str | None = Field(default=None, max_length=150)
    notes: str | None = Field(default=None, max_length=1000)

    @field_validator("name", "type", "location", "notes", mode="before")
    @classmethod
    def trim(cls, value):
        return value.strip() if isinstance(value, str) else value


class PlantInput(PlantFields):
    person_id: int = Field(gt=0)


class PlantOutput(PlantFields):
    model_config = ConfigDict(from_attributes=True)
    id: int
    person_id: int | None
    owner_name: str | None


class PlantCheckOutput(GeminiAnalysis):
    model_config = ConfigDict(from_attributes=True)
    care_suggestions: CareSuggestions | None
    id: int
    plant_id: int | None
    plant_name: str
    plant_type: str
    location: str | None
    symptom: str
    image_path: str | None
    created_at: datetime

    @field_validator("care_suggestions", mode="before")
    @classmethod
    def parse_stored_suggestions(cls, value):
        if isinstance(value, str):
            try:
                value = json.loads(value)
            except (json.JSONDecodeError, ValueError):
                return None
        try:
            return care_suggestions_adapter.validate_python(value)
        except (ValidationError, TypeError, ValueError):
            return None


class PlantCheckInput(PlantAnalysisRequest, GeminiAnalysis):
    plant_id: int = Field(gt=0)
    symptom: str = Field(max_length=2000)


class PlantDetailsOutput(PlantOutput):
    checks: list[PlantCheckOutput]


class PersonDetailsOutput(PersonOutput):
    plants: list[PlantOutput]
