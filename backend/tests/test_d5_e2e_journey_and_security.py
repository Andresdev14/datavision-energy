"""Pruebas E2E del ciclo completo (CSV crudo -> PDF) y endurecimiento de seguridad (Sub-Etapa D5)."""

from collections.abc import Generator
import io
from pathlib import Path

from fastapi.testclient import TestClient
import pandas as pd
import pytest
from sqlalchemy.orm import Session, sessionmaker

from app.config import Settings, validate_production_security
from app.database import build_engine, get_db, init_db
from app.main import app


@pytest.fixture()
def d5_client(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> Generator[TestClient, None, None]:
    """Prepara una instancia aislada de FastAPI con base SQLite y almacenamiento temporal."""
    db_path = tmp_path / "test_d5.db"
    test_engine = build_engine(f"sqlite:///{db_path.as_posix()}")
    TestingSessionLocal = sessionmaker(
        bind=test_engine, autoflush=False, autocommit=False, expire_on_commit=False
    )
    init_db(test_engine)

    import app.services.ingestion_service as ing_mod
    import app.services.cleaning_service as cln_mod
    import app.services.report_service as rep_mod

    monkeypatch.setattr(ing_mod, "BASE_DIR", tmp_path)
    monkeypatch.setattr(cln_mod, "BASE_DIR", tmp_path)
    monkeypatch.setattr(rep_mod, "BASE_DIR", tmp_path)
    for sub in ("raw", "processed", "samples", "reports"):
        (tmp_path / "data" / sub).mkdir(parents=True, exist_ok=True)

    def _override_get_db() -> Generator[Session, None, None]:
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = _override_get_db
    with TestClient(app) as client:
        yield client
    app.dependency_overrides.clear()
    test_engine.dispose()


def _build_realistic_dirty_energy_csv() -> bytes:
    """Genera un CSV horario de 72+ filas con nulos, duplicados, consumo nocturno y picos HVAC."""
    timestamps = pd.date_range(start="2026-12-01 00:00:00", periods=36, freq="1h")
    rows: list[dict[str, object]] = []
    for ts in timestamps:
        hour = int(ts.hour)
        tarifa = 0.24 if 12 <= hour <= 16 else (0.11 if hour <= 5 else 0.17)
        temp_c = 20.0 + (8.0 if 11 <= hour <= 16 else 0.0)
        occ_base = 85.0 if 8 <= hour <= 18 else 0.0

        # Zona HVAC Central (con consumo fantasma nocturno a las 02:00)
        hvac_kwh = 48.0 if hour == 2 else (42.0 if 12 <= hour <= 16 else 14.0)
        rows.append(
            {
                "timestamp": ts.strftime("%Y-%m-%d %H:%M:%S"),
                "sede_id": "SEDE-E2E",
                "zona_circuito": "HVAC Central",
                "kwh_consumo": hvac_kwh,
                "demanda_kw": round(hvac_kwh * 1.28, 2),
                "factor_potencia": 0.84 if hour == 2 else 0.94,
                "tarifa_usd_kwh": tarifa,
                "ocupacion_pct": occ_base,
                "temperatura_c": temp_c,
                "humedad_pct": 62.0,
            }
        )

        # Zona Producción
        prod_kwh = 32.0 if 8 <= hour <= 18 else 6.5
        rows.append(
            {
                "timestamp": ts.strftime("%Y-%m-%d %H:%M:%S"),
                "sede_id": "SEDE-E2E",
                "zona_circuito": "Producción",
                "kwh_consumo": prod_kwh,
                "demanda_kw": round(prod_kwh * 1.35, 2),
                "factor_potencia": 0.91,
                "tarifa_usd_kwh": tarifa,
                "ocupacion_pct": occ_base,
                "temperatura_c": temp_c,
                "humedad_pct": 60.0,
            }
        )

    df = pd.DataFrame(rows)
    # Inyectar valores nulos reales
    df.loc[2, "temperatura_c"] = None
    df.loc[5, "factor_potencia"] = None
    df.loc[9, "kwh_consumo"] = None
    # Inyectar 2 filas duplicadas exactas
    df = pd.concat([df, df.iloc[[0, 1]]], ignore_index=True)
    return df.to_csv(index=False).encode("utf-8")


def test_security_headers_cors_and_production_jwt_guard(d5_client: TestClient) -> None:
    """Valida headers HTTP defensivos, /health v1.0.0 stage D5, CORS Cloudflare y guard de JWT."""
    health = d5_client.get("/health")
    assert health.status_code == 200
    body = health.json()
    assert body["status"] == "ok"
    assert body["stage"] == "D5"
    assert body["version"] == "1.1.0"
    assert body["database"] == "connected"

    assert health.headers.get("x-content-type-options") == "nosniff"
    assert health.headers.get("x-frame-options") == "DENY"
    assert health.headers.get("referrer-policy") == "strict-origin-when-cross-origin"

    cfg_cors = Settings(
        frontend_origin="https://datavision-energy.pages.dev, https://energia.empresa.co/"
    )
    assert "https://datavision-energy.pages.dev" in cfg_cors.allowed_cors_origins
    assert "https://energia.empresa.co" in cfg_cors.allowed_cors_origins

    weak_prod = Settings(environment="production", jwt_secret_key="dv-energy-dev-insecure")
    with pytest.raises(RuntimeError):
        validate_production_security(weak_prod)

    strong_prod = Settings(
        environment="production",
        jwt_secret_key="prod-9b7a1f3d5e2c8a4b6d0e1f2a3c4b5d6e7f8a9b0c",
    )
    validate_production_security(strong_prod)


def test_complete_e2e_lifecycle_from_raw_csv_to_pdf_report(d5_client: TestClient) -> None:
    """Ejecuta el recorrido E2E completo: Auth -> CSV -> Limpieza -> ML -> IA -> PDF binario."""
    # 1. Registro + Login + Perfil
    email = "e2e.operator@datavision.energy"
    password = "SuperPassword2026!"
    reg = d5_client.post(
        "/api/v1/auth/register",
        json={"full_name": "Operador E2E", "email": email, "password": password},
    )
    assert reg.status_code == 201

    login = d5_client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert login.status_code == 200
    headers = {"Authorization": f"Bearer {login.json()['access_token']}"}

    me = d5_client.get("/api/v1/auth/me", headers=headers)
    assert me.status_code == 200
    assert me.json()["email"] == email

    # 2. Subida CSV crudo y vista previa
    csv_bytes = _build_realistic_dirty_energy_csv()
    upload = d5_client.post(
        "/api/v1/datasets/upload",
        headers=headers,
        data={"name": "Planta E2E Diciembre"},
        files={"file": ("planta_e2e.csv", io.BytesIO(csv_bytes), "text/csv")},
    )
    assert upload.status_code == 201
    ds_id = upload.json()["dataset"]["id"]

    preview = d5_client.get(f"/api/v1/datasets/{ds_id}/preview?limit=10", headers=headers)
    assert preview.status_code == 200
    assert preview.json()["version_used"] == "raw"
    assert len(preview.json()["rows"]) == 10

    # 3. Perfilado inicial (con nulos y duplicados) y Limpieza Pandas/NumPy
    profile_raw = d5_client.get(f"/api/v1/processing/{ds_id}/profile", headers=headers)
    assert profile_raw.status_code == 200
    assert profile_raw.json()["missing_cells_total"] >= 3
    assert profile_raw.json()["duplicate_rows"] >= 2

    clean = d5_client.post(
        f"/api/v1/processing/{ds_id}/clean",
        headers=headers,
        json={
            "impute_missing": True,
            "numeric_imputation": "interpolate",
            "remove_duplicates": True,
            "handle_outliers": True,
            "iqr_multiplier": 2.5,
            "normalize_timestamps_and_tariffs": True,
            "prepare_ml_features": True,
        },
    )
    assert clean.status_code == 200
    assert clean.json()["completeness_after"] == 100.0
    assert clean.json()["rows_after"] < clean.json()["rows_before"]

    # 4. Analítica ML + Filtro por zona
    run_ml = d5_client.post(f"/api/v1/analytics/{ds_id}/run?horizon_days=7", headers=headers)
    assert run_ml.status_code == 200
    dash = run_ml.json()
    assert dash["kpis"]["total_kwh"] > 0
    assert len(dash["heatmap"]["days"]) == 7
    assert len(dash["heatmap"]["time_blocks"]) == 6
    assert len(dash["forecast"]["daily_points"]) >= 7
    assert len(dash["forecast"]["points"]) == 7 * 24

    filtered = d5_client.get(
        f"/api/v1/analytics/{ds_id}/dashboard?zona_circuito=HVAC%20Central", headers=headers
    )
    assert filtered.status_code == 200
    assert filtered.json()["zone_breakdown"][0]["zona_circuito"] == "HVAC Central"

    # 5. Insights IA + Chat en lenguaje natural + Historial conversaciones
    insights = d5_client.get(f"/api/v1/ai/{ds_id}/insights", headers=headers)
    assert insights.status_code == 200
    assert len(insights.json()["recommendations"]) == 3

    chat = d5_client.post(
        f"/api/v1/ai/{ds_id}/chat",
        headers=headers,
        json={"question": "¿Dónde se concentra el desperdicio nocturno?"},
    )
    assert chat.status_code == 200
    assert len(chat.json()["messages"]) == 2

    convs = d5_client.get(f"/api/v1/ai/{ds_id}/conversations", headers=headers)
    assert convs.status_code == 200
    assert len(convs.json()) >= 1

    # 6. Generación y descarga binaria real del informe PDF
    rep_gen = d5_client.post(
        f"/api/v1/reports/{ds_id}/generate",
        headers=headers,
        json={
            "title": "Informe Final E2E Planta",
            "export_format": "pdf",
            "sections_included": ["kpis", "zones", "anomalies", "forecast", "ai_recommendations"],
        },
    )
    assert rep_gen.status_code == 201
    report_id = rep_gen.json()["id"]

    rep_list = d5_client.get("/api/v1/reports/", headers=headers)
    assert rep_list.status_code == 200
    assert rep_list.json()["total_reports"] == 1

    rep_pdf = d5_client.get(f"/api/v1/reports/{report_id}/download", headers=headers)
    assert rep_pdf.status_code == 200
    assert rep_pdf.headers["content-type"].startswith("application/pdf")
    assert rep_pdf.content.startswith(b"%PDF-")
