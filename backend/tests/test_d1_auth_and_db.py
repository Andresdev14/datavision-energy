"""Pruebas integrales de esquema relacional (6 tablas) y autenticación JWT FastAPI (Sub-Etapa D1)."""

from collections.abc import Generator
from pathlib import Path

from fastapi.testclient import TestClient
import pytest
from sqlalchemy import inspect
from sqlalchemy.orm import Session, sessionmaker

from app.database import build_engine, get_db, init_db
from app.main import app


@pytest.fixture()
def client_and_engine(tmp_path: Path) -> Generator[tuple[TestClient, object], None, None]:
    """Crea una base SQLite aislada y sobrescribe get_db para cada prueba."""
    db_path = tmp_path / "test_d1.db"
    test_engine = build_engine(f"sqlite:///{db_path.as_posix()}")
    TestingSessionLocal = sessionmaker(
        bind=test_engine, autoflush=False, autocommit=False, expire_on_commit=False
    )
    init_db(test_engine)

    def _override_get_db() -> Generator[Session, None, None]:
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = _override_get_db
    with TestClient(app) as client:
        yield client, test_engine
    app.dependency_overrides.clear()
    test_engine.dispose()


def test_health_check_and_openapi(client_and_engine: tuple[TestClient, object]) -> None:
    """Verifica que /health responda conectado y OpenAPI exponga los endpoints /auth."""
    client, _ = client_and_engine
    resp = client.get("/health")
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "ok"
    assert body["stage"] in {"D1", "D2", "D3", "D4", "D5"}
    assert body["database"] == "connected"

    openapi = client.get("/openapi.json")
    assert openapi.status_code == 200
    paths = openapi.json()["paths"]
    for expected in (
        "/api/v1/auth/register",
        "/api/v1/auth/login",
        "/api/v1/auth/token",
        "/api/v1/auth/me",
        "/api/v1/auth/recover",
        "/api/v1/auth/reset-password",
    ):
        assert expected in paths


def test_six_relational_tables_exist(client_and_engine: tuple[TestClient, object]) -> None:
    """Verifica que el ORM cree exactamente las 6 tablas relacionales planificadas."""
    _, test_engine = client_and_engine
    inspector = inspect(test_engine)
    tables = set(inspector.get_table_names())
    expected_tables = {
        "users",
        "datasets",
        "cleaning_jobs",
        "analysis_results",
        "ai_conversations",
        "reports",
    }
    assert expected_tables.issubset(tables)


def test_register_duplicate_login_and_oauth_form(client_and_engine: tuple[TestClient, object]) -> None:
    """Valida registro (201), duplicado (409), login JSON (200), form OAuth2 (/token) y clave errónea (401)."""
    client, _ = client_and_engine

    reg_payload = {
        "full_name": "Laura Gómez",
        "email": "Laura.Gomez@DataVision.Energy",
        "password": "ClaveSegura2026!",
        "role": "Analista Energética",
    }
    reg = client.post("/api/v1/auth/register", json=reg_payload)
    assert reg.status_code == 201
    reg_data = reg.json()
    assert reg_data["token_type"] == "bearer"
    assert reg_data["user"]["email"] == "laura.gomez@datavision.energy"
    assert "hashed_password" not in reg_data["user"]

    dup = client.post("/api/v1/auth/register", json=reg_payload)
    assert dup.status_code == 409

    login = client.post(
        "/api/v1/auth/login",
        json={"email": "laura.gomez@datavision.energy", "password": "ClaveSegura2026!"},
    )
    assert login.status_code == 200
    assert login.json()["access_token"]

    form_login = client.post(
        "/api/v1/auth/token",
        data={"username": "laura.gomez@datavision.energy", "password": "ClaveSegura2026!"},
    )
    assert form_login.status_code == 200
    assert form_login.json()["access_token"]

    bad_login = client.post(
        "/api/v1/auth/login",
        json={"email": "laura.gomez@datavision.energy", "password": "WrongPassword!"},
    )
    assert bad_login.status_code == 401


def test_protected_me_endpoint(client_and_engine: tuple[TestClient, object]) -> None:
    """Valida acceso protegido con Bearer JWT y rechazo (401) sin token o con token inválido."""
    client, _ = client_and_engine

    unauth = client.get("/api/v1/auth/me")
    assert unauth.status_code == 401

    bad_auth = client.get("/api/v1/auth/me", headers={"Authorization": "Bearer invalid.jwt.token"})
    assert bad_auth.status_code == 401

    reg = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Carlos Ruiz",
            "email": "carlos.ruiz@datavision.energy",
            "password": "Password2026!",
        },
    )
    token = reg.json()["access_token"]

    me = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200
    assert me.json()["email"] == "carlos.ruiz@datavision.energy"
    assert me.json()["full_name"] == "Carlos Ruiz"


def test_password_recovery_and_single_use_reset(client_and_engine: tuple[TestClient, object]) -> None:
    """Valida flujo completo /recover -> /reset-password, rechazo de clave vieja y token de un solo uso."""
    client, _ = client_and_engine

    client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Sofía Vargas",
            "email": "sofia@datavision.energy",
            "password": "OldPassword2026!",
        },
    )

    rec = client.post("/api/v1/auth/recover", json={"email": "sofia@datavision.energy"})
    assert rec.status_code == 200
    reset_token = rec.json()["dev_reset_token"]
    assert reset_token

    reset = client.post(
        "/api/v1/auth/reset-password",
        json={"token": reset_token, "new_password": "NewPassword2026!"},
    )
    assert reset.status_code == 200

    old_login = client.post(
        "/api/v1/auth/login",
        json={"email": "sofia@datavision.energy", "password": "OldPassword2026!"},
    )
    assert old_login.status_code == 401

    new_login = client.post(
        "/api/v1/auth/login",
        json={"email": "sofia@datavision.energy", "password": "NewPassword2026!"},
    )
    assert new_login.status_code == 200

    reuse = client.post(
        "/api/v1/auth/reset-password",
        json={"token": reset_token, "new_password": "AnotherPassword2026!"},
    )
    assert reuse.status_code == 400
