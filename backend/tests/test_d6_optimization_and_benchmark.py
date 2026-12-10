"""Pruebas de Score de Eficiencia, Simulador What-If/ROI, Benchmarking y Chat IA v1.1.0."""

from collections.abc import Generator
from pathlib import Path

from fastapi.testclient import TestClient
import pytest
from sqlalchemy.orm import Session, sessionmaker

from app.database import build_engine, get_db, init_db
from app.main import app


@pytest.fixture()
def v11_client(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> Generator[tuple[TestClient, dict[str, str], int], None, None]:
    """Prepara BD aislada, usuario autenticado y dataset de demostración Planta Norte."""
    db_path = tmp_path / "test_v11.db"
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
                "full_name": "Analista v1.1",
                "email": "v11.tester@datavision.energy",
                "password": "Password2026!",
            },
        )
        headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}
        sample = client.post("/api/v1/datasets/load-sample", headers=headers)
        assert sample.status_code == 201
        ds_id = sample.json()["dataset"]["id"]
        yield client, headers, ds_id
    app.dependency_overrides.clear()
    test_engine.dispose()


def test_efficiency_score_and_budget_alerts(
    v11_client: tuple[TestClient, dict[str, str], int],
) -> None:
    """Valida cálculo de Score (0-100, Grado A-D) y detección de presupuesto excedido."""
    client, headers, ds_id = v11_client

    resp = client.get(
        f"/api/v1/analytics/{ds_id}/efficiency-score?monthly_budget_usd=2500",
        headers=headers,
    )
    assert resp.status_code == 200
    data = resp.json()
    assert 0 <= data["overall_score"] <= 100
    assert data["grade"] in {"A", "B", "C", "D"}
    assert len(data["breakdown"]) == 4
    assert data["budget_status"] == "excedido"
    assert any(a["level"] == "critical" for a in data["alerts"])


def test_what_if_simulation_solar_and_roi(
    v11_client: tuple[TestClient, dict[str, str], int],
) -> None:
    """Valida Simulador What-If, perfil 24h, 4 palancas, CO2 evitado y retorno financiero."""
    client, headers, ds_id = v11_client

    resp = client.post(
        f"/api/v1/analytics/{ds_id}/simulate",
        headers=headers,
        json={
            "night_hvac_reduction_pct": 80,
            "peak_load_shift_pct": 35,
            "solar_pv_capacity_kwp": 100,
            "target_power_factor": 0.97,
            "capex_investment_usd": 20000,
        },
    )
    assert resp.status_code == 200
    sim = resp.json()
    assert sim["saved_monthly_kwh"] > 0
    assert sim["saved_monthly_usd"] > 0
    assert sim["annual_savings_usd"] > 0
    assert sim["payback_months"] is not None and sim["payback_months"] > 0
    assert len(sim["hourly_profile"]) == 24
    assert len(sim["levers"]) == 4


def test_multi_site_benchmark_and_ai_conversation_resume(
    v11_client: tuple[TestClient, dict[str, str], int],
) -> None:
    """Valida carga de 2ª Sede Logística Sur, /compare multi-sede y reanudación de chat IA."""
    client, headers, ds_a_id = v11_client

    bench = client.post("/api/v1/datasets/load-benchmark", headers=headers)
    assert bench.status_code == 201
    ds_b_id = bench.json()["dataset"]["id"]

    comp = client.get(
        f"/api/v1/analytics/compare?dataset_a_id={ds_a_id}&dataset_b_id={ds_b_id}",
        headers=headers,
    )
    assert comp.status_code == 200
    comp_data = comp.json()
    assert comp_data["dataset_a_id"] == ds_a_id
    assert comp_data["dataset_b_id"] == ds_b_id
    assert comp_data["efficiency_winner"] in {
        comp_data["dataset_a_name"],
        comp_data["dataset_b_name"],
    }
    assert len(comp_data["zone_comparison"]) >= 5

    # Crear conversación IA y recuperarla mediante GET /{dataset_id}/conversations/{conv_id}
    chat = client.post(
        f"/api/v1/ai/{ds_a_id}/chat",
        headers=headers,
        json={"question": "¿Cuál es el desperdicio nocturno actual?"},
    )
    assert chat.status_code == 200
    conv_id = chat.json()["conversation_id"]

    resumed = client.get(
        f"/api/v1/ai/{ds_a_id}/conversations/{conv_id}",
        headers=headers,
    )
    assert resumed.status_code == 200
    assert resumed.json()["conversation_id"] == conv_id
    assert len(resumed.json()["messages"]) == 2
