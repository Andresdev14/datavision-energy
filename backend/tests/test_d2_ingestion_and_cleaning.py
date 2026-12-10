"""Pruebas integrales de ingesta CSV/Excel, Open-Meteo/tarifas y limpieza Pandas/NumPy (Sub-Etapa D2)."""

from collections.abc import Generator
import io
from pathlib import Path

from fastapi.testclient import TestClient
import pandas as pd
import pytest
from sqlalchemy.orm import Session, sessionmaker

from app.database import build_engine, get_db, init_db
from app.main import app


@pytest.fixture()
def auth_client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Generator[tuple[TestClient, str, dict[str, str]], None, None]:
    """Crea una base SQLite aislada, directorios temporales de datos y un usuario autenticado."""
    db_path = tmp_path / "test_d2.db"
    test_engine = build_engine(f"sqlite:///{db_path.as_posix()}")
    TestingSessionLocal = sessionmaker(
        bind=test_engine, autoflush=False, autocommit=False, expire_on_commit=False
    )
    init_db(test_engine)

    # Aislar rutas de archivos en tmp_path para no ensuciar backend/data/
    import app.services.ingestion_service as ing_mod
    import app.services.cleaning_service as cln_mod

    monkeypatch.setattr(ing_mod, "BASE_DIR", tmp_path)
    monkeypatch.setattr(cln_mod, "BASE_DIR", tmp_path)
    (tmp_path / "data" / "raw").mkdir(parents=True, exist_ok=True)
    (tmp_path / "data" / "processed").mkdir(parents=True, exist_ok=True)
    (tmp_path / "data" / "samples").mkdir(parents=True, exist_ok=True)

    def _override_get_db() -> Generator[Session, None, None]:
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = _override_get_db
    with TestClient(app) as client:
        reg = client.post(
            "/api/v1/auth/register",
            json={
                "full_name": "Ana Torres",
                "email": "ana.torres@datavision.energy",
                "password": "Password2026!",
            },
        )
        token = reg.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}
        yield client, token, headers
    app.dependency_overrides.clear()
    test_engine.dispose()


def test_upload_csv_with_semicolon_and_nulls_preview(auth_client: tuple[TestClient, str, dict[str, str]]) -> None:
    """Valida subida de CSV con ';', nulos, duplicados y preview JSON sin NaN."""
    client, _, headers = auth_client
    csv_body = (
        "timestamp;sede_id;zona_circuito;kwh_consumo;demanda_kw;temperatura_c\n"
        "2026-11-18 08:00:00;PLANTA-N1;HVAC Central;64.2;92.4;24.6\n"
        "2026-11-18 09:00:00;PLANTA-N1;Producción;58.9;88.1;NULL\n"
        "2026-11-18 09:00:00;PLANTA-N1;Producción;58.9;88.1;\n"
        "2026-11-18 10:00:00;PLANTA-N1;HVAC Central;340.5;390.0;27.1\n"
    ).encode("utf-8")

    resp = client.post(
        "/api/v1/datasets/upload",
        headers=headers,
        files={"file": ("consumo_semicolon.csv", io.BytesIO(csv_body), "text/csv")},
    )
    assert resp.status_code == 201
    data = resp.json()
    ds = data["dataset"]
    assert ds["source_type"] == "csv"
    assert ds["row_count"] == 4
    assert ds["column_count"] == 6
    assert ds["completeness_pct"] < 100.0
    assert ds["schema_summary"]["missing_cells"] == 2
    assert ds["schema_summary"]["duplicate_rows"] == 1

    preview = client.get(f"/api/v1/datasets/{ds['id']}/preview?limit=10&offset=0", headers=headers)
    assert preview.status_code == 200
    prev_data = preview.json()
    assert prev_data["version_used"] == "raw"
    assert prev_data["rows"][1]["temperatura_c"] is None


def test_upload_excel_xlsx_and_reject_invalid_file(auth_client: tuple[TestClient, str, dict[str, str]]) -> None:
    """Valida subida de Excel (.xlsx) real en memoria y rechazo (400) de extensiones inválidas."""
    client, _, headers = auth_client

    df_excel = pd.DataFrame(
        {
            "timestamp": ["2026-11-18 01:00:00", "2026-11-18 02:00:00"],
            "sede_id": ["PLANTA-N1", "PLANTA-N1"],
            "zona_circuito": ["Servidores TI", "Servidores TI"],
            "kwh_consumo": [31.2, 30.8],
            "demanda_kw": [34.0, 33.6],
        }
    )
    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as writer:
        df_excel.to_excel(writer, index=False)
    buf.seek(0)

    ok = client.post(
        "/api/v1/datasets/upload",
        headers=headers,
        files={
            "file": (
                "medidores.xlsx",
                buf,
                "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            )
        },
    )
    assert ok.status_code == 201
    assert ok.json()["dataset"]["source_type"] == "excel"
    assert ok.json()["dataset"]["row_count"] == 2

    bad = client.post(
        "/api/v1/datasets/upload",
        headers=headers,
        files={"file": ("notas.txt", io.BytesIO(b"contenido invalido"), "text/plain")},
    )
    assert bad.status_code == 400


def test_load_sample_and_user_ownership_isolation(auth_client: tuple[TestClient, str, dict[str, str]]) -> None:
    """Valida carga de dataset de demostración (1,208 filas con inyecciones) y aislamiento entre usuarios."""
    client, _, headers = auth_client

    sample_resp = client.post("/api/v1/datasets/load-sample", headers=headers)
    assert sample_resp.status_code == 201
    ds_id = sample_resp.json()["dataset"]["id"]
    assert sample_resp.json()["dataset"]["row_count"] == 1208

    # Segundo usuario no puede consultar ni limpiar ni borrar el dataset del primer usuario
    reg2 = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Otro Usuario",
            "email": "otro@datavision.energy",
            "password": "OtherPassword2026!",
        },
    )
    headers2 = {"Authorization": f"Bearer {reg2.json()['access_token']}"}

    assert client.get(f"/api/v1/datasets/{ds_id}", headers=headers2).status_code == 404
    assert client.get(f"/api/v1/processing/{ds_id}/profile", headers=headers2).status_code == 404
    assert client.delete(f"/api/v1/datasets/{ds_id}", headers=headers2).status_code == 404


def test_sync_external_open_meteo_mocked_and_tariffs(
    auth_client: tuple[TestClient, str, dict[str, str]],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Valida enriquecimiento con Open-Meteo (mock HTTP) y tarifas horarias Valle/Llano/Pico."""
    client, _, headers = auth_client

    csv_body = (
        "timestamp,sede_id,zona_circuito,kwh_consumo,temperatura_c\n"
        "2026-11-18 03:00:00,PLANTA-N1,HVAC Central,61.2,\n"
        "2026-11-18 14:00:00,PLANTA-N1,HVAC Central,84.6,\n"
    ).encode("utf-8")
    up = client.post(
        "/api/v1/datasets/upload",
        headers=headers,
        files={"file": ("clima_sync.csv", io.BytesIO(csv_body), "text/csv")},
    )
    ds_id = up.json()["dataset"]["id"]

    from app.services.ingestion_service import IngestionService

    def _fake_open_meteo(self, latitude: float, longitude: float, start_date: str, end_date: str) -> pd.DataFrame:
        return pd.DataFrame(
            {
                "ts_hour": pd.to_datetime(["2026-11-18 03:00:00", "2026-11-18 14:00:00"]),
                "ext_temp_c": [18.5, 31.4],
                "ext_hum_pct": [78.0, 48.0],
            }
        )

    monkeypatch.setattr(IngestionService, "_fetch_open_meteo_hourly", _fake_open_meteo)

    sync = client.post(
        f"/api/v1/datasets/{ds_id}/sync-external",
        headers=headers,
        json={"latitude": 4.711, "longitude": -74.0721, "sync_weather": True, "enrich_tariffs": True},
    )
    assert sync.status_code == 200
    body = sync.json()
    assert body["weather_source"] == "open-meteo-api"
    assert body["weather_nulls_filled"] == 2
    assert body["tariffs_updated"] is True
    assert body["dataset"]["completeness_pct"] == 100.0

    preview = client.get(f"/api/v1/datasets/{ds_id}/preview", headers=headers).json()
    assert preview["rows"][0]["temperatura_c"] == 18.5
    assert preview["rows"][0]["tarifa_usd_kwh"] == 0.11  # 03:00 Valle
    assert preview["rows"][1]["temperatura_c"] == 31.4
    assert preview["rows"][1]["tarifa_usd_kwh"] == 0.24  # 14:00 Pico


def test_profile_and_idempotent_cleaning_pipeline(auth_client: tuple[TestClient, str, dict[str, str]]) -> None:
    """Valida perfilado por variable, limpieza idempotente (100% completitud) e historial de trabajos."""
    client, _, headers = auth_client

    sample = client.post("/api/v1/datasets/load-sample", headers=headers)
    ds_id = sample.json()["dataset"]["id"]

    profile = client.get(f"/api/v1/processing/{ds_id}/profile", headers=headers)
    assert profile.status_code == 200
    prof_data = profile.json()
    assert prof_data["missing_cells_total"] == 24
    assert prof_data["duplicate_rows"] == 8
    assert prof_data["outlier_cells_total"] > 0
    assert prof_data["completeness_pct"] < 100.0

    clean1 = client.post(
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
    assert clean1.status_code == 200
    c1 = clean1.json()
    assert c1["rows_before"] == 1208
    assert c1["rows_after"] == 1200
    assert c1["job"]["duplicates_removed"] == 8
    assert c1["job"]["missing_filled_count"] == 24
    assert c1["job"]["outliers_handled"] >= 5
    assert c1["completeness_after"] == 100.0
    for derived_col in ("hora", "dia_semana", "es_fin_de_semana", "franja_tarifaria", "costo_usd"):
        assert derived_col in c1["columns_added"]

    # Idempotencia: re-ejecutar sobre raw_file_path genera exactamente el mismo resultado
    clean2 = client.post(f"/api/v1/processing/{ds_id}/clean", headers=headers, json={})
    assert clean2.status_code == 200
    assert clean2.json()["rows_after"] == c1["rows_after"]
    assert clean2.json()["completeness_after"] == 100.0

    history = client.get(f"/api/v1/processing/{ds_id}/history", headers=headers)
    assert history.status_code == 200
    assert len(history.json()) == 2
