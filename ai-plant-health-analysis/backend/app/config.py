import base64
import binascii
import os
import ssl
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy.exc import ArgumentError
from sqlalchemy.engine import make_url


load_dotenv(Path(__file__).resolve().parents[1] / ".env")


def cors_origins() -> list[str]:
    default = "http://localhost:5173,https://ai-plant-frontend-blush.vercel.app"
    return [origin.strip().rstrip("/") for origin in os.getenv("CORS_ORIGINS", default).split(",") if origin.strip()]


def gemini_api_key() -> str:
    return os.getenv("GEMINI_API_KEY", "").strip()


def gemini_model() -> str:
    return os.getenv("GEMINI_MODEL", "gemini-3.5-flash").strip()


def max_image_bytes() -> int:
    megabytes = int(os.getenv("MAX_IMAGE_MB", "4"))
    if megabytes <= 0:
        raise RuntimeError("MAX_IMAGE_MB must be positive")
    return megabytes * 1024 * 1024


def database_url() -> str:
    url = os.getenv("DATABASE_URL", "").strip()

    if not url:
        raise RuntimeError("DATABASE_URL is missing")

    if not url.startswith("mysql+pymysql://"):
        raise RuntimeError("DATABASE_URL must use the mysql+pymysql driver")

    try:
        parsed_url = make_url(url)
    except (ArgumentError, ValueError):
        raise RuntimeError("DATABASE_URL is invalid") from None

    if parsed_url.database and parsed_url.database.casefold() == "railway":
        raise RuntimeError("The shared railway database is reserved for another application")
    if set(parsed_url.query) - {"charset"}:
        raise RuntimeError("Only the charset option is supported in DATABASE_URL")

    expected_database = os.getenv("EXPECTED_DATABASE_NAME", "ai_plant_db").strip()
    if not expected_database:
        raise RuntimeError("EXPECTED_DATABASE_NAME is missing")
    if parsed_url.database != expected_database:
        raise RuntimeError("DATABASE_URL must target the configured database")

    return url


def database_connect_args() -> dict:
    url = make_url(database_url())
    local_hosts = {"localhost", "127.0.0.1", "::1"}
    configured_mode = os.getenv("DATABASE_SSL_MODE", "").strip()
    if not configured_mode and url.host not in local_hosts:
        raise RuntimeError("DATABASE_SSL_MODE is required for a remote database")
    mode = (configured_mode or "DISABLED").upper()
    if mode == "DISABLED":
        if url.host not in local_hosts:
            raise RuntimeError("DATABASE_SSL_MODE=DISABLED is allowed only for local MySQL")
        return {"ssl_disabled": True}
    if mode not in {"VERIFY_CA", "VERIFY_IDENTITY"}:
        raise RuntimeError(
            "Use VERIFY_CA or VERIFY_IDENTITY for remote MySQL. "
            "REQUIRED does not authenticate the server, and DISABLED is local only."
        )

    ca_path = os.getenv("DATABASE_SSL_CA", "").strip()
    ca_base64 = os.getenv("DATABASE_SSL_CA_BASE64", "").strip()
    if ca_path and ca_base64:
        raise RuntimeError("Set only one of DATABASE_SSL_CA or DATABASE_SSL_CA_BASE64")

    try:
        if ca_path:
            path = Path(ca_path).expanduser()
            if not path.is_file():
                raise RuntimeError("DATABASE_SSL_CA does not point to a readable CA certificate")
            context = ssl.create_default_context(cafile=str(path))
        elif ca_base64:
            pem = base64.b64decode(ca_base64, validate=True).decode("ascii")
            context = ssl.create_default_context(cadata=pem)
        else:
            context = ssl.create_default_context()
    except (binascii.Error, UnicodeDecodeError, ssl.SSLError) as exc:
        raise RuntimeError("The configured database CA certificate is invalid") from exc

    if ca_path or ca_base64:
        # Match PyMySQL's compatibility with MySQL-generated certificates on Python 3.13+.
        # The explicitly supplied CA still has to validate the server's certificate chain.
        context.verify_flags &= ~ssl.VERIFY_X509_STRICT
    context.verify_mode = ssl.CERT_REQUIRED
    context.check_hostname = mode == "VERIFY_IDENTITY"
    return {"ssl": context}
