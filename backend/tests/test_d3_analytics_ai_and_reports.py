"""Pruebas integrales de analítica, Scikit-learn ML, módulo IA e informes exportables (Sub-Etapa D3)."""

from collections.abc import Generator
import io
from pathlib import Path

from fastapi.testclient import TestClient
import httpx
import pytest
from sqlalchemy.orm import Session, sessionmaker

from app.config import settings
from app.database import build_engine, get_db, init_db
from app.main import app


@pytest.fixture()
def d3_client(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> Generator[tuple[TestClient, dict[str, str], int], None, None]:
    """Prepara BD aislada, usuario autenticado y dataset de demostración ya limpiado."""
    db_path = tmp_path / "test_d3.db"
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
        reg = client.post(
            "/api/v1/auth/register",
            json={
                "full_name": "Andrés Montero",
                "email": "d3.tester@datavision.energy",
                "password": "Password2026!",
            },
        )
        headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}
        sample = client.post("/api/v1/datasets/load-sample", headers=headers)
        ds_id = sample.json()["dataset"]["id"]
        clean = client.post(f"/api/v1/processing/{ds_id}/clean", headers=headers, json={})
        assert clean.status_code == 200
        yield client, headers, ds_id
    app.dependency_overrides.clear()
    test_engine.dispose()


def test_analytics_dashboard_isolation_forest_and_forecast(
    d3_client: tuple[TestClient, dict[str, str], int],
) -> None:
    """Valida KPIs, 5 zonas, heatmap 7x6, anomalías IsolationForest y pronóstico GradientBoosting."""
    client, headers, ds_id = d3_client

    resp = client.get(f"/api/v1/analytics/{ds_id}/dashboard?horizon_days=7", headers=headers)
    assert resp.status_code == 200
    body = resp.json()

    kpis = body["kpis"]
    assert kpis["total_kwh"] > 10000
    assert kpis["peak_demand_kw"] > 0
    assert kpis["estimated_cost_usd"] > 0
    assert kpis["active_anomalies_count"] >= 3
    assert kpis["phantom_waste_kwh"] > 0

    assert len(body["zone_breakdown"]) == 5
    assert body["zone_breakdown"][0]["zona_circuito"] == "HVAC Central"

    heatmap = body["heatmap"]
    assert len(heatmap["days"]) == 7
    assert len(heatmap["time_blocks"]) == 6
    assert len(heatmap["matrix_kwh"]) == 7
    assert len(heatmap["matrix_kwh"][0]) == 6

    anomalies = body["anomalies"]
    assert any(a["category"] == "Consumo fantasma nocturno" for a in anomalies)

    forecast = body["forecast"]
    assert forecast["horizon_days"] == 7
    assert len(forecast["points"]) == 7 * 24
    assert len(forecast["daily_points"]) == 7
    assert forecast["predicted_peak_kw"] > 0

    metrics = body["model_metrics"]
    assert "IsolationForest" in metrics["anomaly_model"]
    assert "GradientBoostingRegressor" in metrics["forecast_model"]
    assert metrics["r2"] is not None and metrics["r2"] > 0.7


def test_analytics_filters_and_minimal_generic_csv(
    d3_client: tuple[TestClient, dict[str, str], int],
) -> None:
    """Valida filtros por zona y degradación elegante sobre un CSV mínimo genérico."""
    client, headers, ds_id = d3_client

    filtered = client.get(
        f"/api/v1/analytics/{ds_id}/dashboard?zona_circuito=HVAC%20Central",
        headers=headers,
    )
    assert filtered.status_code == 200
    f_body = filtered.json()
    assert len(f_body["zone_breakdown"]) == 1
    assert f_body["zone_breakdown"][0]["zona_circuito"] == "HVAC Central"

    # CSV mínimo de 10 filas con una sola métrica numérica
    mini_csv = "fecha,valor\n" + "\n".join(
        f"2026-11-0{i + 1} 10:00:00,{10 + i * 2}" for i in range(9)
    ) + "\n2026-11-10 10:00:00,120\n"
    up = client.post(
        "/api/v1/datasets/upload",
        headers=headers,
        files={"file": ("mini.csv", io.BytesIO(mini_csv.encode("utf-8")), "text/csv")},
    )
    mini_id = up.json()["dataset"]["id"]

    mini_dash = client.get(f"/api/v1/analytics/{mini_id}/dashboard", headers=headers)
    assert mini_dash.status_code == 200
    assert mini_dash.json()["kpis"]["total_kwh"] > 0
    assert len(mini_dash.json()["forecast"]["daily_points"]) == 7


def test_ai_insights_and_multi_turn_natural_language_chat(
    d3_client: tuple[TestClient, dict[str, str], int],
) -> None:
    """Valida resumen ejecutivo, 3 recomendaciones cuantificadas y chat multi-turno persistido."""
    client, headers, ds_id = d3_client

    insights = client.get(f"/api/v1/ai/{ds_id}/insights", headers=headers)
    assert insights.status_code == 200
    ins_data = insights.json()
    assert len(ins_data["recommendations"]) == 3
    assert ins_data["impact_highlights"]["monthly_savings_usd"] > 0
    assert "kWh" in ins_data["executive_summary"]

    turn1 = client.post(
        f"/api/v1/ai/{ds_id}/chat",
        headers=headers,
        json={"question": "¿Dónde hay mayor desperdicio nocturno y cuántas anomalías se detectaron?"},
    )
    assert turn1.status_code == 200
    t1 = turn1.json()
    conv_id = t1["conversation_id"]
    assert "fantasma" in t1["answer"].lower() or "anomal" in t1["answer"].lower()
    assert len(t1["messages"]) == 2

    turn2 = client.post(
        f"/api/v1/ai/{ds_id}/chat",
        headers=headers,
        json={"question": "¿Cuál es el pronóstico de demanda para los próximos 7 días?", "conversation_id": conv_id},
    )
    assert turn2.status_code == 200
    t2 = turn2.json()
    assert t2["conversation_id"] == conv_id
    assert len(t2["messages"]) == 4

    convs = client.get(f"/api/v1/ai/{ds_id}/conversations", headers=headers)
    assert convs.status_code == 200
    assert len(convs.json()) == 1
    assert convs.json()[0]["message_count"] == 4


def test_ai_external_gemini_provider_mocked(
    d3_client: tuple[TestClient, dict[str, str], int],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Valida uso de Gemini API cuando LLM_API_KEY está configurada (mediante mock HTTP)."""
    client, headers, ds_id = d3_client
    monkeypatch.setattr(settings, "llm_api_key", "fake-gemini-key-for-test")

    import app.services.ai_service as ai_mod

    class _FakeResp:
        def raise_for_status(self) -> None:
            return None

        def json(self) -> dict:
            return {
                "candidates": [
                    {
                        "content": {
                            "parts": [
                                {"text": "Respuesta Gemini simulada basada en métricas reales de Planta Norte."}
                            ]
                        }
                    }
                ]
            }

    class _FakeHttpClient:
        def __init__(self, *args, **kwargs) -> None:
            pass

        def __enter__(self):
            return self

        def __exit__(self, *args) -> None:
            return None

        def post(self, url, json=None, **kwargs):
            assert "generativelanguage.googleapis.com" in url
            return _FakeResp()

    monkeypatch.setattr(ai_mod.httpx, "Client", _FakeHttpClient)

    chat = client.post(
        f"/api/v1/ai/{ds_id}/chat",
        headers=headers,
        json={"question": "Dame un resumen breve del consumo."},
    )
    assert chat.status_code == 200
    assert chat.json()["provider"].startswith("gemini:")
    assert "Respuesta Gemini simulada" in chat.json()["answer"]


def test_reports_generation_download_all_formats_and_ownership(
    d3_client: tuple[TestClient, dict[str, str], int],
) -> None:
    """Valida generación y descarga real en PDF, XLSX, CSV y JSON, más control de propiedad."""
    client, headers, ds_id = d3_client

    generated_ids: dict[str, int] = {}
    for fmt in ("pdf", "xlsx", "csv", "json"):
        gen = client.post(
            f"/api/v1/reports/{ds_id}/generate",
            headers=headers,
            json={"title": f"Auditoría {fmt.upper()}", "export_format": fmt},
        )
        assert gen.status_code == 201
        generated_ids[fmt] = gen.json()["id"]

    listing = client.get("/api/v1/reports/", headers=headers)
    assert listing.status_code == 200
    l_data = listing.json()
    assert l_data["total_reports"] == 4
    assert l_data["documented_savings_usd"] > 0

    # Descargar PDF y validar magic bytes %PDF-
    dl_pdf = client.get(f"/api/v1/reports/{generated_ids['pdf']}/download", headers=headers)
    assert dl_pdf.status_code == 200
    assert dl_pdf.headers["content-type"].startswith("application/pdf")
    assert dl_pdf.content.startswith(b"%PDF-")

    # Descargar XLSX, CSV y JSON
    dl_xlsx = client.get(f"/api/v1/reports/{generated_ids['xlsx']}/download", headers=headers)
    assert dl_xlsx.status_code == 200 and len(dl_xlsx.content) > 1000

    dl_csv = client.get(f"/api/v1/reports/{generated_ids['csv']}/download", headers=headers)
    assert dl_csv.status_code == 200 and b"SECCION,CAMPO_O_ZONA" in dl_csv.content

    dl_json = client.get(f"/api/v1/reports/{generated_ids['json']}/download", headers=headers)
    assert dl_json.status_code == 200 and "kpis" in dl_json.json()

    # Otro usuario no puede consultar ni descargar informes ajenos
    reg2 = client.post(
        "/api/v1/auth/register",
        json={"full_name": "Usuario Ajeno", "email": "ajeno@datavision.energy", "password": "Password2026!"},
    )
    headers2 = {"Authorization": f"Bearer {reg2.json()['access_token']}"}
    assert client.get(f"/api/v1/reports/{generated_ids['pdf']}/download", headers=headers2).status_code == 404
