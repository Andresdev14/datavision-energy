"""Pruebas de integración OpenRouter AI, modos de análisis, fallback y /status (v1.2.0)."""

from collections.abc import Generator
from pathlib import Path

from fastapi.testclient import TestClient
import pytest
from sqlalchemy.orm import Session, sessionmaker

from app.config import settings
from app.database import build_engine, get_db, init_db
from app.main import app


@pytest.fixture()
def or_client(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> Generator[tuple[TestClient, dict[str, str], int], None, None]:
    """Prepara BD aislada, usuario autenticado y dataset de muestra para pruebas OpenRouter."""
    db_path = tmp_path / "test_or.db"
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
                "full_name": "OpenRouter Tester",
                "email": "or.tester@datavision.energy",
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


def test_ai_status_and_connection_test_endpoint(
    or_client: tuple[TestClient, dict[str, str], int],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Valida GET /ai/status y POST /ai/test-connection con OpenRouter mockeado."""
    client, headers, _ = or_client

    status_resp = client.get("/api/v1/ai/status", headers=headers)
    assert status_resp.status_code == 200
    status_data = status_resp.json()
    assert status_data["default_model"] == "openrouter/free"
    assert any(m["id"] == "openrouter/free" for m in status_data["recommended_models"])

    # Sin clave devuelve connected=False de forma controlada
    monkeypatch.setattr(settings, "openrouter_api_key", "")
    no_key = client.post("/api/v1/ai/test-connection", headers=headers, json={})
    assert no_key.status_code == 200
    assert no_key.json()["connected"] is False

    import app.services.ai_service as ai_mod

    class _FakeResp:
        status_code = 200

        def raise_for_status(self) -> None:
            return None

        def json(self) -> dict:
            return {
                "model": "meta-llama/llama-3.3-70b-instruct:free",
                "choices": [{"message": {"content": "OK"}}],
            }

    class _FakeHttpClient:
        def __init__(self, *args, **kwargs) -> None:
            pass

        def __enter__(self):
            return self

        def __exit__(self, *args) -> None:
            return None

        def post(self, url, headers=None, json=None, **kwargs):
            assert url == "https://openrouter.ai/api/v1/chat/completions"
            assert headers["Authorization"] == "Bearer sk-or-v1-test-header-key"
            assert json["model"] == "meta-llama/llama-3.3-70b-instruct:free"
            return _FakeResp()

    monkeypatch.setattr(ai_mod.httpx, "Client", _FakeHttpClient)

    ok_conn = client.post(
        "/api/v1/ai/test-connection",
        headers={**headers, "X-OpenRouter-Key": "sk-or-v1-test-header-key"},
        json={"model": "meta-llama/llama-3.3-70b-instruct:free"},
    )
    assert ok_conn.status_code == 200
    assert ok_conn.json()["connected"] is True
    assert ok_conn.json()["model_used"] == "meta-llama/llama-3.3-70b-instruct:free"


def test_openrouter_insights_chat_multiturn_and_rate_limit_fallback(
    or_client: tuple[TestClient, dict[str, str], int],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Valida OpenRouter en /insights y /chat con modo auditoría y fallback automático ante 429."""
    client, headers, ds_id = or_client
    monkeypatch.setattr(settings, "openrouter_api_key", "sk-or-v1-server-key")

    import app.services.ai_service as ai_mod

    calls: list[dict] = []

    class _RateLimitResp:
        status_code = 429

        def raise_for_status(self) -> None:
            raise RuntimeError("429 Too Many Requests")

    class _OkResp:
        status_code = 200

        def __init__(self, model_name: str, text: str) -> None:
            self._model = model_name
            self._text = text

        def raise_for_status(self) -> None:
            return None

        def json(self) -> dict:
            return {
                "model": self._model,
                "choices": [{"message": {"content": self._text}}],
            }

    class _FakeHttpClient:
        def __init__(self, *args, **kwargs) -> None:
            pass

        def __enter__(self):
            return self

        def __exit__(self, *args) -> None:
            return None

        def post(self, url, headers=None, json=None, **kwargs):
            assert url == "https://openrouter.ai/api/v1/chat/completions"
            assert headers["Authorization"] == "Bearer sk-or-v1-server-key"
            calls.append(json)
            if json["model"] == "openrouter/free" and len(calls) == 1:
                return _RateLimitResp()
            return _OkResp(
                model_name=json["model"],
                text=f"Análisis OpenRouter ({json['model']}) completado con datos de Planta Norte.",
            )

    monkeypatch.setattr(ai_mod.httpx, "Client", _FakeHttpClient)

    # 1. Insights prueba fallback automático tras 429 en el primer intento
    ins = client.get(f"/api/v1/ai/{ds_id}/insights", headers=headers)
    assert ins.status_code == 200
    assert ins.json()["provider"].startswith("openrouter:")
    assert len(calls) >= 2

    # 2. Chat multi-turno con analysis_mode="audit" y modelo explícito
    chat1 = client.post(
        f"/api/v1/ai/{ds_id}/chat",
        headers=headers,
        json={
            "question": "¿Qué desperdicio nocturno urge corregir?",
            "analysis_mode": "audit",
            "model": "google/gemma-3-27b-it:free",
        },
    )
    assert chat1.status_code == 200
    c1 = chat1.json()
    assert c1["provider"] == "openrouter:google/gemma-3-27b-it:free"
    assert "Análisis OpenRouter" in c1["answer"]
    conv_id = c1["conversation_id"]

    # Turno 2 debe incluir mensajes previos en la llamada a OpenRouter
    chat2 = client.post(
        f"/api/v1/ai/{ds_id}/chat",
        headers=headers,
        json={
            "question": "¿Y cuánto ahorramos al mes?",
            "conversation_id": conv_id,
            "analysis_mode": "savings",
        },
    )
    assert chat2.status_code == 200
    assert len(chat2.json()["messages"]) == 4
    last_payload = calls[-1]
    assert len(last_payload["messages"]) >= 4
