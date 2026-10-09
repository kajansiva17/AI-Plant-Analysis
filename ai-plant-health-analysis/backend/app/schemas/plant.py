from typing import Annotated

from pydantic import BaseModel, Field, StringConstraints, field_validator


PlantName = Annotated[str, StringConstraints(min_length=1, max_length=100)]
PlantType = Annotated[str, StringConstraints(min_length=1, max_length=50)]
Location = Annotated[str, StringConstraints(max_length=150)]
Symptom = Annotated[str, StringConstraints(min_length=1, max_length=2000)]
CareSuggestions = Annotated[list[Annotated[str, StringConstraints(min_length=1, max_length=500)]], Field(min_length=3, max_length=3)]


class PlantAnalysisRequest(BaseModel):
    plant_id: int | None = Field(default=None, gt=0)
    plant_name: PlantName
    plant_type: PlantType
    location: Location | None = None
    symptom: Symptom

    @field_validator("plant_name", "plant_type", "location", "symptom", mode="before")
    @classmethod
    def trim_input(cls, value):
        if isinstance(value, str):
            return value.strip()
        return value

    @field_validator("location")
    @classmethod
    def blank_location_is_none(cls, value):
        return value or None


class GeminiAnalysis(BaseModel):
    possible_issue: Annotated[str, StringConstraints(min_length=1, max_length=500)]
    explanation: Annotated[str, StringConstraints(min_length=1, max_length=2000)]
    care_suggestions: CareSuggestions
    expert_advice: Annotated[str, StringConstraints(min_length=1, max_length=1000)]


class PlantAnalysisResponse(GeminiAnalysis):
    check_id: int | None
    plant_name: str
    plant_type: str
    location: str | None
    disclaimer: str
