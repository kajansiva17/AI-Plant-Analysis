import base64
import ssl

import pytest

from app.config import cors_origins, database_connect_args, database_url


def test_database_url_requires_expected_database(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "mysql+pymysql://user:secret@localhost:3306/ai_plant_db")
    monkeypatch.setenv("EXPECTED_DATABASE_NAME", "ai_plant_db")
    assert database_url().endswith("/ai_plant_db")

    monkeypatch.setenv("DATABASE_URL", "mysql+pymysql://user:secret@localhost:3306/railway")
    monkeypatch.setenv("EXPECTED_DATABASE_NAME", "railway")
    with pytest.raises(RuntimeError, match="reserved") as error:
        database_url()
    assert "secret" not in str(error.value)


def test_database_url_cannot_override_tls_settings(monkeypatch):
    monkeypatch.setenv(
        "DATABASE_URL", "mysql+pymysql://user:secret@database.example/ai_plant_db?ssl_disabled=true"
    )
    monkeypatch.setenv("EXPECTED_DATABASE_NAME", "ai_plant_db")
    with pytest.raises(RuntimeError, match="charset"):
        database_url()


def test_local_database_ssl_can_be_explicitly_disabled(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "mysql+pymysql://user:secret@localhost:3306/ai_plant_db")
    monkeypatch.setenv("EXPECTED_DATABASE_NAME", "ai_plant_db")
    monkeypatch.setenv("DATABASE_SSL_MODE", "DISABLED")
    assert database_connect_args() == {"ssl_disabled": True}


def test_verified_database_ssl_from_base64_ca(monkeypatch):
    der = ssl.create_default_context().get_ca_certs(binary_form=True)[0]
    pem = ssl.DER_cert_to_PEM_cert(der)
    monkeypatch.setenv("DATABASE_URL", "mysql+pymysql://user:secret@database.example:3306/ai_plant_db")
    monkeypatch.setenv("EXPECTED_DATABASE_NAME", "ai_plant_db")
    monkeypatch.setenv("DATABASE_SSL_MODE", "VERIFY_IDENTITY")
    monkeypatch.setenv("DATABASE_SSL_CA_BASE64", base64.b64encode(pem.encode()).decode())
    monkeypatch.delenv("DATABASE_SSL_CA", raising=False)
    context = database_connect_args()["ssl"]
    assert context.verify_mode == ssl.CERT_REQUIRED
    assert context.check_hostname is True
    assert not context.verify_flags & ssl.VERIFY_X509_STRICT


def test_unverified_production_ssl_modes_are_rejected(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "mysql+pymysql://user:secret@database.example:3306/ai_plant_db")
    monkeypatch.setenv("EXPECTED_DATABASE_NAME", "ai_plant_db")
    monkeypatch.setenv("DATABASE_SSL_MODE", "REQUIRED")
    with pytest.raises(RuntimeError, match="VERIFY_CA"):
        database_connect_args()


def test_remote_database_cannot_disable_tls(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "mysql+pymysql://user:secret@database.example:3306/ai_plant_db")
    monkeypatch.setenv("EXPECTED_DATABASE_NAME", "ai_plant_db")
    monkeypatch.setenv("DATABASE_SSL_MODE", "DISABLED")
    with pytest.raises(RuntimeError, match="only for local"):
        database_connect_args()


def test_default_cors_includes_local_and_deployed_frontend(monkeypatch):
    monkeypatch.delenv("CORS_ORIGINS", raising=False)
    assert "http://localhost:5173" in cors_origins()
    assert "https://ai-plant-frontend-blush.vercel.app" in cors_origins()
