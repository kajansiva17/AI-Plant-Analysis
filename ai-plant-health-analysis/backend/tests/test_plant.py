from unittest.mock import AsyncMock
import json
from io import BytesIO

import pytest
from fastapi.testclient import TestClient
from PIL import Image
from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app import image_storage
from app.main import app
from app.models import Plant, PlantCheck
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


def image_bytes(format="PNG"):
    output = BytesIO()
    Image.new("RGB", (8, 8), color="green").save(output, format=format)
    return output.getvalue()


@pytest.fixture(autouse=True)
def test_database():
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    @event.listens_for(engine, "connect")
    def enable_foreign_keys(connection, _):
        connection.execute("PRAGMA foreign_keys=ON")
    Base.metadata.create_all(engine)
    def override_db():
        with Session(engine) as session:
            yield session
    app.dependency_overrides[get_db] = override_db
    yield engine
    app.dependency_overrides.clear()
    engine.dispose()


@pytest.fixture(autouse=True)
def mock_gemini(monkeypatch):
    mock = AsyncMock(return_value=ANALYSIS)
    monkeypatch.setattr("app.routers.plant.analyze_plant", mock)
    return mock


@pytest.fixture(autouse=True)
def temporary_images(monkeypatch, tmp_path):
    monkeypatch.setattr(image_storage, "UPLOAD_DIR", tmp_path)


def test_health():
    assert client.get("/health").json() == {"status": "ok"}


def test_valid_request_and_structured_response(mock_gemini):
    response = client.post("/api/analyze", json=VALID)
    assert response.status_code == 200
    result = PlantAnalysisResponse.model_validate(response.json())
    assert result.plant_name == "Tomato"
    assert len(result.care_suggestions) == 3
    assert "educational purposes" in result.disclaimer
    assert result.check_id is None
    assert client.get("/api/plant-checks").json() == []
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
    assert client.get("/api/plant-checks").json() == []


@pytest.mark.parametrize("category, expected", [
    ("invalid_response", 502), ("upstream", 502), ("timeout", 504),
    ("rate_limit", 429), ("unavailable", 503),
])
def test_analysis_errors_are_safe_and_specific(mock_gemini, category, expected):
    mock_gemini.side_effect = AnalysisServiceError(category)
    response = client.post("/api/analyze", json=VALID)
    assert response.status_code == expected
    assert "secret" not in response.text
    assert client.get("/api/plant-checks").json() == []


def test_history_handles_json_strings_plain_text_and_null(test_database):
    for value in (json.dumps(ANALYSIS.care_suggestions), "older plain text", None):
        with Session(test_database) as db:
            db.add(PlantCheck(
                plant_name="Tomato", plant_type="Vegetable", symptom="Yellow leaves",
                possible_issue=ANALYSIS.possible_issue, explanation=ANALYSIS.explanation,
                care_suggestions=value, expert_advice=ANALYSIS.expert_advice,
            ))
            db.commit()
    checks = client.get("/api/plant-checks")
    assert checks.status_code == 200
    assert [check["care_suggestions"] for check in checks.json()] == [None, None, ANALYSIS.care_suggestions]


def test_people_and_plants_crud_with_linked_check():
    person = client.post("/api/people", json={"name": "Kumar", "email": "Kumar@example.com"})
    assert person.status_code == 201
    person_id = person.json()["id"]
    duplicate = client.post("/api/people", json={"name": "Other", "email": "kumar@example.com"})
    assert duplicate.status_code == 409
    plant = client.post("/api/plants", json={"name": "Tomato", "type": "Vegetable", "person_id": person_id})
    assert plant.status_code == 201
    plant_id = plant.json()["id"]
    check = client.post("/api/analyze", json={**VALID, "plant_id": plant_id})
    assert check.status_code == 200
    check_id = check.json()["check_id"]
    assert client.get("/api/plant-checks", params={"plant_id": plant_id}).json()[0]["id"] == check_id
    details = client.get(f"/api/plants/{plant_id}")
    assert details.status_code == 200
    assert details.json()["checks"][0]["care_suggestions"] == ANALYSIS.care_suggestions
    updated_check = client.put(f"/api/plant-checks/{check_id}", json={**VALID, **ANALYSIS.model_dump(), "plant_id": plant_id, "symptom": "New leaf spots"})
    assert updated_check.status_code == 200
    assert updated_check.json()["symptom"] == "New leaf spots"
    assert client.put(f"/api/people/{person_id}", json={"name": "Kumar S", "email": "kumar@example.com"}).status_code == 200
    assert client.put(f"/api/plants/{plant_id}", json={"name": "Tomato 2", "type": "Vegetable", "person_id": person_id}).status_code == 200
    assert client.delete(f"/api/people/{person_id}").status_code == 409
    assert client.get(f"/api/plants/{plant_id}").json()["person_id"] == person_id
    assert client.delete(f"/api/plants/{plant_id}").status_code == 204
    assert client.get(f"/api/plant-checks/{check_id}").json()["plant_id"] is None
    assert client.delete(f"/api/plant-checks/{check_id}").status_code == 204
    assert client.delete(f"/api/people/{person_id}").status_code == 204
    assert client.get("/api/plant-checks").json() == []


def test_owner_assignment_filtering_and_image_check(mock_gemini):
    person_a = client.post("/api/people", json={"name": "Person A", "email": "a@example.com"}).json()["id"]
    person_b = client.post("/api/people", json={"name": "Person B", "email": "b@example.com"}).json()["id"]
    def add_plant(name, owner):
        response = client.post("/api/plants", json={"name": name, "type": "Flower", "person_id": owner})
        assert response.status_code == 201
        return response.json()["id"]
    rose = add_plant("Rose", person_a)
    mango = add_plant("Mango", person_a)
    banana = add_plant("Banana", person_b)
    assert {plant["name"] for plant in client.get(f"/api/people/{person_a}/plants").json()} == {"Rose", "Mango"}
    assert [plant["name"] for plant in client.get(f"/api/people/{person_b}/plants").json()] == ["Banana"]
    assert client.get(f"/api/people/{person_a}").json()["plant_count"] == 2
    assert client.get(f"/api/people/{person_b}").json()["plant_count"] == 1
    assert len(client.get("/api/plants", params={"person_id": person_a}).json()) == 2
    image = image_bytes()
    checked = client.post("/api/plant-checks/analyze", data={"plant_id": rose, "symptom": "Spots"}, files={"image": ("rose.png", image, "image/png")})
    assert checked.status_code == 200
    assert mock_gemini.await_args.args[0] == "Rose"
    assert mock_gemini.await_args.args[4:] == (image, "image/png")
    assert len(client.get(f"/api/plants/{rose}/checks").json()) == 1
    assert client.get(f"/api/plants/{mango}/checks").json() == []
    assert client.get(f"/api/plants/{banana}/checks").json() == []
    moved = client.put(f"/api/plants/{mango}", json={"name": "Mango", "type": "Fruit", "person_id": person_b})
    assert moved.status_code == 200
    assert moved.json()["owner_name"] == "Person B"
    assert [plant["name"] for plant in client.get(f"/api/people/{person_a}/plants").json()] == ["Rose"]
    assert {plant["name"] for plant in client.get(f"/api/people/{person_b}/plants").json()} == {"Mango", "Banana"}
    assert client.get(f"/api/people/{person_a}").json()["plant_count"] == 1
    assert client.get(f"/api/people/{person_b}").json()["plant_count"] == 2
    assert client.post("/api/plants", json={"name": "Orphan", "type": "Flower"}).status_code == 422
    assert client.post("/api/plants", json={"name": "Orphan", "type": "Flower", "person_id": 99999}).status_code == 404
    assert client.put(f"/api/plants/{rose}", json={"name": "Rose", "type": "Flower", "person_id": 99999}).status_code == 404
    assert client.delete(f"/api/people/{person_a}").status_code == 409
    assert client.get(f"/api/plants/{rose}").status_code == 200


def test_legacy_unassigned_plant_can_be_assigned(test_database):
    with Session(test_database) as db:
        legacy = Plant(name="Existing plant", type="Flower")
        db.add(legacy)
        db.commit()
        legacy_id = legacy.id
    owner = client.post("/api/people", json={"name": "Owner", "email": "owner@example.com"}).json()["id"]
    assert client.get(f"/api/plants/{legacy_id}").json()["person_id"] is None
    assigned = client.put(f"/api/plants/{legacy_id}", json={"name": "Existing plant", "type": "Flower", "person_id": owner})
    assert assigned.status_code == 200
    assert assigned.json()["person_id"] == owner
    assert assigned.json()["owner_name"] == "Owner"


def test_image_check_rejects_invalid_links_and_files(mock_gemini):
    person = client.post("/api/people", json={"name": "Owner", "email": "owner@example.com"}).json()["id"]
    plant = client.post("/api/plants", json={"name": "Rose", "type": "Flower", "person_id": person}).json()["id"]
    def send(plant_id, content, mime):
        return client.post("/api/plant-checks/analyze", data={"plant_id": plant_id, "symptom": "Spots"}, files={"image": ("plant", content, mime)})
    assert send(99999, b"image", "image/png").status_code == 404
    assert send(plant, b"image", "text/plain").status_code == 415
    assert send(plant, b"not an image", "image/png").status_code == 422
    assert send(plant, b"", "image/png").status_code == 422
    assert send(plant, b"x" * (10 * 1024 * 1024 + 1), "image/png").status_code == 413
    mock_gemini.assert_not_awaited()


@pytest.mark.parametrize("mode", ["image", "text", "both"])
def test_optional_image_analysis_modes_are_saved(mode, mock_gemini, temporary_images):
    person = client.post("/api/people", json={"name": "Owner", "email": "owner@example.com"}).json()["id"]
    plant = client.post("/api/plants", json={"name": "Rose", "type": "Flower", "person_id": person}).json()["id"]
    image = image_bytes()
    data = {"plant_id": plant}
    if mode in ("text", "both"):
        data["symptom"] = "  Yellow spots  "
    files = {"image": ("rose.png", image, "image/png")} if mode in ("image", "both") else None
    response = client.post("/api/plant-checks/analyze", data=data, files=files)
    assert response.status_code == 200
    check_id = response.json()["check_id"]
    check = client.get(f"/api/plant-checks/{check_id}").json()
    assert check["plant_id"] == plant
    assert check["symptom"] == ("Yellow spots" if mode in ("text", "both") else "")
    assert check["care_suggestions"] == ANALYSIS.care_suggestions
    assert mock_gemini.await_args.args[4:] == ((image, "image/png") if mode in ("image", "both") else (None, None))
    image_response = client.get(f"/api/plant-checks/{check_id}/image")
    if mode in ("image", "both"):
        assert check["image_path"].endswith(".png")
        assert image_response.status_code == 200
        assert image_response.content == image
        if mode == "image":
            updated = client.put(f"/api/plant-checks/{check_id}", json={**VALID, **ANALYSIS.model_dump(), "plant_id": plant, "symptom": ""})
            assert updated.status_code == 200
            assert updated.json()["image_path"] == check["image_path"]
    else:
        assert check["image_path"] is None
        assert image_response.status_code == 404
        assert client.put(f"/api/plant-checks/{check_id}", json={**VALID, **ANALYSIS.model_dump(), "plant_id": plant, "symptom": ""}).status_code == 422


@pytest.mark.parametrize("symptom", [None, "", "   "])
def test_optional_inputs_require_one_present(symptom, mock_gemini):
    person = client.post("/api/people", json={"name": "Owner", "email": "owner@example.com"}).json()["id"]
    plant = client.post("/api/plants", json={"name": "Rose", "type": "Flower", "person_id": person}).json()["id"]
    data = {"plant_id": plant}
    if symptom is not None:
        data["symptom"] = symptom
    response = client.post("/api/plant-checks/analyze", data=data)
    assert response.status_code == 422
    assert "Please upload a plant image or describe your plant problem." in response.text
    mock_gemini.assert_not_awaited()
    assert client.get("/api/plant-checks").json() == []


def test_image_only_gemini_failure_saves_nothing(mock_gemini, temporary_images):
    person = client.post("/api/people", json={"name": "Owner", "email": "owner@example.com"}).json()["id"]
    plant = client.post("/api/plants", json={"name": "Rose", "type": "Flower", "person_id": person}).json()["id"]
    mock_gemini.side_effect = AnalysisServiceError("upstream")
    response = client.post("/api/plant-checks/analyze", data={"plant_id": plant}, files={"image": ("rose.png", image_bytes(), "image/png")})
    assert response.status_code == 502
    assert client.get("/api/plant-checks").json() == []
    assert list(image_storage.UPLOAD_DIR.iterdir()) == []


def test_non_plant_image_is_not_saved(mock_gemini):
    person = client.post("/api/people", json={"name": "Owner", "email": "owner@example.com"}).json()["id"]
    plant = client.post("/api/plants", json={"name": "Rose", "type": "Flower", "person_id": person}).json()["id"]
    mock_gemini.side_effect = AnalysisServiceError("unusable_image")
    response = client.post("/api/plant-checks/analyze", data={"plant_id": plant}, files={"image": ("plant.png", image_bytes(), "image/png")})
    assert response.status_code == 422
    assert "recognizable plant" in response.text
    assert client.get("/api/plant-checks").json() == []
    assert list(image_storage.UPLOAD_DIR.iterdir()) == []


@pytest.mark.parametrize("format,mime", [("PNG", "image/png"), ("JPEG", "image/jpeg"), ("WEBP", "image/webp")])
def test_supported_decoded_image_formats(format, mime, mock_gemini):
    person = client.post("/api/people", json={"name": "Owner", "email": "owner@example.com"}).json()["id"]
    plant = client.post("/api/plants", json={"name": "Rose", "type": "Flower", "person_id": person}).json()["id"]
    content = image_bytes(format)
    response = client.post("/api/plant-checks/analyze", data={"plant_id": plant}, files={"image": ("plant", content, mime)})
    assert response.status_code == 200
    assert mock_gemini.await_args.args[4:] == (content, mime)


@pytest.mark.parametrize("filename,content,mime,expected", [
    ("file.pdf", b"%PDF-1.4", "application/pdf", 415),
    ("file.txt", b"plant", "text/plain", 415),
    ("file.zip", b"PK\x03\x04data", "application/zip", 415),
    ("fake.png", b"\x89PNG\r\n\x1a\ncorrupt", "image/png", 422),
    ("fake.jpg", b"\xff\xd8\xffcorrupt", "image/jpeg", 422),
    ("empty.png", b"", "image/png", 422),
])
def test_invalid_files_never_reach_gemini(filename, content, mime, expected, mock_gemini):
    person = client.post("/api/people", json={"name": "Owner", "email": "owner@example.com"}).json()["id"]
    plant = client.post("/api/plants", json={"name": "Rose", "type": "Flower", "person_id": person}).json()["id"]
    response = client.post("/api/plant-checks/analyze", data={"plant_id": plant}, files={"image": (filename, content, mime)})
    assert response.status_code == expected
    mock_gemini.assert_not_awaited()
    assert client.get("/api/plant-checks").json() == []


def test_image_content_must_match_mime_and_size_setting(mock_gemini, monkeypatch):
    person = client.post("/api/people", json={"name": "Owner", "email": "owner@example.com"}).json()["id"]
    plant = client.post("/api/plants", json={"name": "Rose", "type": "Flower", "person_id": person}).json()["id"]
    response = client.post("/api/plant-checks/analyze", data={"plant_id": plant}, files={"image": ("plant.png", image_bytes("JPEG"), "image/png")})
    assert response.status_code == 422
    monkeypatch.setattr("app.routers.plant.max_image_bytes", lambda: 10)
    response = client.post("/api/plant-checks/analyze", data={"plant_id": plant}, files={"image": ("plant.png", image_bytes(), "image/png")})
    assert response.status_code == 413
    mock_gemini.assert_not_awaited()


def test_failed_database_commit_removes_saved_image(mock_gemini, test_database, monkeypatch):
    person = client.post("/api/people", json={"name": "Owner", "email": "owner@example.com"}).json()["id"]
    plant = client.post("/api/plants", json={"name": "Rose", "type": "Flower", "person_id": person}).json()["id"]
    def failing_commit(session):
        raise RuntimeError("database unavailable")

    monkeypatch.setattr(Session, "commit", failing_commit)
    with pytest.raises(RuntimeError, match="database unavailable"):
        client.post("/api/plant-checks/analyze", data={"plant_id": plant}, files={"image": ("plant.png", image_bytes(), "image/png")})
    assert list(image_storage.UPLOAD_DIR.iterdir()) == []
    with Session(test_database) as db:
        assert db.query(PlantCheck).count() == 0
