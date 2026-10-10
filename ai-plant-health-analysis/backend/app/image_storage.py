from pathlib import Path
from uuid import uuid4


UPLOAD_DIR = Path(__file__).resolve().parents[1] / "uploads"
EXTENSIONS = {"image/jpeg": ".jpg", "image/png": ".png", "image/webp": ".webp"}


def save_image(data: bytes, mime_type: str) -> str:
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    filename = f"{uuid4().hex}{EXTENSIONS[mime_type]}"
    path = UPLOAD_DIR / filename
    try:
        with path.open("xb") as file:
            file.write(data)
    except OSError:
        path.unlink(missing_ok=True)
        raise
    return filename


def image_file(filename: str) -> Path | None:
    if filename != Path(filename).name or Path(filename).suffix not in EXTENSIONS.values():
        return None
    path = UPLOAD_DIR / filename
    return path if path.is_file() else None
