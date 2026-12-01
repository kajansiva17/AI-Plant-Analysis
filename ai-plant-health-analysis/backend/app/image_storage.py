from uuid import uuid4


EXTENSIONS = {"image/jpeg": ".jpg", "image/png": ".png", "image/webp": ".webp"}


def image_name(mime_type: str) -> str:
    return f"{uuid4().hex}{EXTENSIONS[mime_type]}"
