import os
from pathlib import Path

from dotenv import dotenv_values, load_dotenv


load_dotenv(Path(__file__).resolve().parents[1] / ".env")


def cors_origins() -> list[str]:
    return [origin.strip() for origin in os.getenv("CORS_ORIGINS", "http://localhost:5173").split(",") if origin.strip()]


def gemini_api_key() -> str:
    return os.getenv("GEMINI_API_KEY", "").strip()


def gemini_model() -> str:
    return os.getenv("GEMINI_MODEL", "gemini-3.5-flash").strip()


def database_url() -> str:
    url = (dotenv_values(Path(__file__).resolve().parents[1] / ".env").get("DATABASE_URL") or "").strip()
    if not url:
        raise RuntimeError("DATABASE_URL is missing from backend/.env")
    if not url.startswith("mysql+pymysql://"):
        raise RuntimeError("DATABASE_URL must use the mysql+pymysql driver")
    return url
