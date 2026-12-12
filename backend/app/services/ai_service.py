"""Servicio de interpretación inteligente, recomendaciones y consultas en lenguaje natural (OpenRouter + Gemini + respaldo analítico)."""

from datetime import datetime, timezone
import json
import time
from typing import Any

import httpx
from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import settings
from app.models.analysis import AiConversation, AnalysisResult
from app.models.dataset import Dataset
from app.schemas.ai_schemas import (
    AiAnalysisMode,
    AiChatMessage,
    AiChatRequest,
    AiChatResponse,
    AiConnectionTestResponse,
    AiConversationSummary,
    AiInsightsResponse,
    AiModelOption,
    AiRecommendationItem,
    AiStatusResponse,
)
from app.services.analytics_service import CO2_KG_PER_KWH, AnalyticsService


RECOMMENDED_OPENROUTER_MODELS: list[AiModelOption] = [
    AiModelOption(id="openrouter/free", label="OpenRouter Free Router (Automático)", tier="free"),
    AiModelOption(id="meta-llama/llama-3.3-70b-instruct:free", label="Llama 3.3 70B Instruct (Gratis)", tier="free"),
    AiModelOption(id="google/gemma-3-27b-it:free", label="Gemma 3 27B IT (Gratis)", tier="free"),
    AiModelOption(id="deepseek/deepseek-chat-v3-0324:free", label="DeepSeek V3 0324 (Gratis)", tier="free"),
    AiModelOption(id="google/gemini-2.5-flash", label="Gemini 2.5 Flash (OpenRouter)", tier="pro"),
    AiModelOption(id="openai/gpt-4o-mini", label="GPT-4o Mini (OpenRouter)", tier="pro"),
    AiModelOption(id="anthropic/claude-3.5-haiku", label="Claude 3.5 Haiku (OpenRouter)", tier="pro"),
]

FREE_MODEL_FALLBACK_CHAIN: tuple[str, ...] = (
    "openrouter/free",
    "meta-llama/llama-3.3-70b-instruct:free",
    "google/gemma-3-27b-it:free",
)

ANALYSIS_MODE_INSTRUCTIONS: dict[AiAnalysisMode, str] = {
    "general": "Responde de forma clara, precisa y accionable en español citando cifras reales.",
    "audit": (
        "Actúa como auditor energético industrial: prioriza anomalías críticas, carga fantasma "
        "nocturna, factor de potencia y pérdidas técnicas con cifras exactas."
    ),
    "savings": (
        "Actúa como consultor de eficiencia y ROI: prioriza acciones con menor tiempo de retorno, "
        "reducción de pico tarifario, solar fotovoltaica y ahorro mensual en USD y kWh."
    ),
    "forecast": (
        "Enfócate en la proyección Scikit-learn, métricas R²/MAE/RMSE, picos próximos esperados, "
        "correlación térmica y perfiles diarios K-Means."
    ),
    "executive": (
        "Redacta en tono de resumen gerencial conciso orientado a toma de decisiones financieras, "
        "cumplimiento presupuestal y reducción de huella de carbono."
    ),
}


class AiService:
    """Genera resúmenes ejecutivos, recomendaciones cuantificadas y chat analítico en español."""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.analytics = AnalyticsService(db)

    @staticmethod
    def _build_structured_context(dataset: Dataset, analysis: AnalysisResult) -> dict[str, Any]:
        kpis = analysis.kpis or {}
        series_data = analysis.series_data or {}
        zones = series_data.get("zone_breakdown", [])
        tariffs = series_data.get("tariff_breakdown", [])
        trend = series_data.get("trend_series", [])
        anomalies = analysis.anomalies or []
        forecast = analysis.forecast or {}
        metrics = analysis.model_metrics or {}
        heatmap = analysis.heatmap_matrix or {}

        days_count = max(len(trend), 1)
        avg_daily_kwh = float(kpis.get("avg_daily_kwh", 0.0) or 0.0)
        est_cost = float(kpis.get("estimated_cost_usd", 0.0) or 0.0)

        return {
            "dataset_name": dataset.name,
            "rows": dataset.row_count,
            "completeness_pct": dataset.completeness_pct,
            "kpis": kpis,
            "projected_monthly_kwh": round(avg_daily_kwh * 30.0, 2),
            "projected_monthly_cost_usd": round((est_cost / days_count) * 30.0, 2),
            "top_zones": zones[:3],
            "all_zones": zones,
            "tariffs": tariffs,
            "top_anomalies": anomalies[:8],
            "cluster_profiles": forecast.get("cluster_profiles", []),
            "forecast_summary": {
                "horizon_days": forecast.get("horizon_days"),
                "predicted_total_kwh": forecast.get("predicted_total_kwh"),
                "predicted_peak_kw": forecast.get("predicted_peak_kw"),
                "predicted_peak_timestamp": forecast.get("predicted_peak_timestamp"),
                "peak_alert_message": forecast.get("peak_alert_message"),
            },
            "model_metrics": metrics,
            "heatmap_hotspot": heatmap.get("hotspot_summary"),
        }

    @staticmethod
    def _build_deterministic_recommendations(ctx: dict[str, Any]) -> list[AiRecommendationItem]:
        kpis = ctx["kpis"]
        zones = ctx["top_zones"]
        top_zone = zones[0]["zona_circuito"] if zones else "HVAC Central"
        phantom_kwh = float(kpis.get("phantom_waste_kwh", 0.0) or 0.0)
        total_kwh = float(kpis.get("total_kwh", 0.0) or 0.0)
        avg_tariff = float(kpis.get("avg_tariff_usd_kwh", 0.17) or 0.17)
        avg_pf = kpis.get("avg_power_factor")
        peak_kw = float(kpis.get("peak_demand_kw", 0.0) or 0.0)

        recs: list[AiRecommendationItem] = []

        rec1_kwh = round(max(phantom_kwh * 3.0, total_kwh * 0.08), 1)
        rec1_usd = round(rec1_kwh * avg_tariff, 2)
        recs.append(
            AiRecommendationItem(
                priority=1,
                title=f"Programar apagado automático nocturno en {top_zone}",
                description=(
                    f"Se detectaron {phantom_kwh:.1f} kWh de consumo fantasma en horarios sin ocupación. "
                    "Automatizar horarios de apagado/setback reduce desperdicio base sin afectar la operación."
                ),
                category="Eficiencia Operativa",
                estimated_savings_kwh_month=rec1_kwh,
                estimated_savings_usd_month=rec1_usd,
                estimated_co2_reduction_kg=round(rec1_kwh * CO2_KG_PER_KWH, 1),
            )
        )

        rec2_kwh = round(max(total_kwh * 0.045, peak_kw * 2.5), 1)
        rec2_usd = round(rec2_kwh * 0.24, 2)
        recs.append(
            AiRecommendationItem(
                priority=2,
                title="Desplazar cargas diferibles fuera de hora Pico (12:00–16:00)",
                description=(
                    f"{ctx['forecast_summary'].get('peak_alert_message', 'Gestionar demanda pico')} "
                    "Mover pre-enfriamiento o procesos no críticos a tarifa Valle ($0.11/kWh) evita penalizaciones."
                ),
                category="Gestión de Demanda",
                estimated_savings_kwh_month=rec2_kwh,
                estimated_savings_usd_month=rec2_usd,
                estimated_co2_reduction_kg=round(rec2_kwh * CO2_KG_PER_KWH, 1),
            )
        )

        rec3_kwh = round(max(total_kwh * 0.025, 180.0), 1)
        rec3_usd = round(rec3_kwh * avg_tariff, 2)
        pf_msg = f"El factor de potencia promedio es {avg_pf:.2f}. " if avg_pf is not None else ""
        recs.append(
            AiRecommendationItem(
                priority=3,
                title="Mantenimiento preventivo y corrección de factor de potencia",
                description=(
                    f"{pf_msg}Inspeccionar banco de capacitores, filtros y variadores en los circuitos con picos "
                    "anómalos para sostener cos(phi) >= 0.95."
                ),
                category="Mantenimiento Predictivo",
                estimated_savings_kwh_month=rec3_kwh,
                estimated_savings_usd_month=rec3_usd,
                estimated_co2_reduction_kg=round(rec3_kwh * CO2_KG_PER_KWH, 1),
            )
        )
        return recs

    @staticmethod
    def _build_deterministic_summary(ctx: dict[str, Any]) -> str:
        kpis = ctx["kpis"]
        zones = ctx["top_zones"]
        top_zone_str = (
            f"{zones[0]['zona_circuito']} concentra el {zones[0]['share_pct']:.1f}% del consumo ({zones[0]['kwh_consumo']:.1f} kWh)"
            if zones
            else "Consumo concentrado en el circuito principal"
        )
        r_val = kpis.get("thermal_correlation_r")
        corr_txt = f" con correlación térmica r = {r_val:.2f}" if r_val is not None else ""
        r2_val = ctx["model_metrics"].get("r2")
        r2_txt = f" (R2 = {r2_val:.2f})" if r2_val is not None else ""

        return (
            f"• El conjunto '{ctx['dataset_name']}' acumula {kpis.get('total_kwh', 0):.1f} kWh "
            f"(${kpis.get('estimated_cost_usd', 0):.2f} USD) con una proyección mensual de "
            f"{ctx.get('projected_monthly_kwh', 0):.1f} kWh (${ctx.get('projected_monthly_cost_usd', 0):.2f} USD) y pico máximo de {kpis.get('peak_demand_kw', 0):.1f} kW.\n"
            f"• {top_zone_str}{corr_txt}.\n"
            f"• Isolation Forest identificó {kpis.get('active_anomalies_count', 0)} anomalías "
            f"({kpis.get('critical_anomalies_count', 0)} críticas) y {kpis.get('phantom_waste_kwh', 0):.1f} kWh de consumo fantasma nocturno.\n"
            f"• El modelo predictivo{r2_txt} proyecta {ctx['forecast_summary'].get('predicted_total_kwh', 0):.1f} kWh "
            f"para los próximos {ctx['forecast_summary'].get('horizon_days', 7)} días. "
            f"{ctx['forecast_summary'].get('peak_alert_message', '')}"
        )

    @staticmethod
    def _resolve_openrouter_key(override_api_key: str | None = None) -> str:
        if override_api_key and override_api_key.strip():
            return override_api_key.strip()
        return settings.openrouter_api_key.strip()

    @staticmethod
    def _extract_openrouter_content(payload: dict[str, Any]) -> str | None:
        choices = payload.get("choices") or []
        if not choices:
            return None
        message = (choices[0] or {}).get("message") or {}
        content = message.get("content")
        if isinstance(content, str):
            text_out = content.strip()
            return text_out or None
        if isinstance(content, list):
            parts = [str(item.get("text", "")) for item in content if isinstance(item, dict)]
            joined = "".join(parts).strip()
            return joined or None
        return None

    @classmethod
    def _call_openrouter_api(
        cls,
        messages: list[dict[str, str]],
        api_key: str,
        model: str | None = None,
        max_tokens: int = 900,
    ) -> tuple[str, str] | None:
        """Invoca OpenRouter Chat Completions API con fallback automático entre modelos gratuitos."""
        cleaned_key = api_key.strip()
        if not cleaned_key:
            return None

        requested_model = (model or settings.openrouter_model or "openrouter/free").strip()
        candidate_models = [requested_model]
        if requested_model == "openrouter/free" or requested_model.endswith(":free"):
            for fb in FREE_MODEL_FALLBACK_CHAIN:
                if fb not in candidate_models:
                    candidate_models.append(fb)

        url = f"{settings.openrouter_base_url.rstrip('/')}/chat/completions"
        headers = {
            "Authorization": f"Bearer {cleaned_key}",
            "Content-Type": "application/json",
            "HTTP-Referer": settings.openrouter_site_url,
            "X-Title": settings.openrouter_app_name,
        }

        for candidate in candidate_models:
            body = {
                "model": candidate,
                "messages": messages,
                "temperature": 0.25,
                "max_tokens": max_tokens,
            }
            try:
                with httpx.Client(timeout=18.0) as client:
                    resp = client.post(url, headers=headers, json=body)
                    resp.raise_for_status()
                    data = resp.json()
                text_out = cls._extract_openrouter_content(data)
                if text_out:
                    effective_model = str(data.get("model") or candidate)
                    return text_out, effective_model
            except Exception:
                continue
        return None

    @staticmethod
    def _call_gemini_api(prompt: str) -> str | None:
        """Invoca Gemini API si LLM_API_KEY está configurada; retorna None ante cualquier fallo."""
        if not settings.llm_api_key.strip():
            return None

        url = (
            f"https://generativelanguage.googleapis.com/v1beta/models/"
            f"{settings.llm_model}:generateContent?key={settings.llm_api_key.strip()}"
        )
        body = {
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {"temperature": 0.25, "maxOutputTokens": 650},
        }
        try:
            with httpx.Client(timeout=12.0) as client:
                resp = client.post(url, json=body)
                resp.raise_for_status()
                data = resp.json()
            candidates = data.get("candidates") or []
            if not candidates:
                return None
            parts = (candidates[0].get("content") or {}).get("parts") or []
            text_out = "".join(str(p.get("text", "")) for p in parts).strip()
            return text_out or None
        except Exception:
            return None

    @staticmethod
    def _answer_question_deterministically(
        question: str,
        ctx: dict[str, Any],
        recs: list[AiRecommendationItem],
        analysis_mode: AiAnalysisMode = "general",
    ) -> str:
        q = question.lower()
        kpis = ctx["kpis"]
        zones = ctx.get("all_zones") or ctx["top_zones"]
        anomalies = ctx["top_anomalies"]
        forecast = ctx["forecast_summary"]
        metrics = ctx["model_metrics"]

        if analysis_mode == "audit" and not any(
            w in q for w in ("pronost", "pronóst", "ahorr", "solar", "roi")
        ):
            top_a = anomalies[0] if anomalies else None
            top_msg = (
                f"\n• Hallazgo principal: **{top_a['zona_circuito']}** el {top_a['timestamp']} ({top_a['description']})."
                if top_a
                else ""
            )
            return (
                f"**Auditoría Energética — {ctx['dataset_name']}:**\n"
                f"• Anomalías detectadas: **{kpis.get('active_anomalies_count', 0)}** ({kpis.get('critical_anomalies_count', 0)} críticas).\n"
                f"• Desperdicio fantasma nocturno: **{kpis.get('phantom_waste_kwh', 0):.1f} kWh** (${kpis.get('potential_savings_usd', 0):.2f} USD).\n"
                f"• Factor de potencia medio: **{kpis.get('avg_power_factor') or 'N/A'}**."
                f"{top_msg}"
            )

        if any(w in q for w in ("anomal", "fantasma", "desperd", "noche", "nocturn", "raro", "inusual")):
            top_a = anomalies[0] if anomalies else None
            top_msg = (
                f" El evento principal ocurrió el {top_a['timestamp']} en **{top_a['zona_circuito']}** ({top_a['description']})."
                if top_a
                else ""
            )
            return (
                f"Se detectaron **{kpis.get('active_anomalies_count', 0)} anomalías** ({kpis.get('critical_anomalies_count', 0)} críticas) "
                f"y **{kpis.get('phantom_waste_kwh', 0):.1f} kWh** de consumo fantasma nocturno, representando un desperdicio estimado de "
                f"**${kpis.get('potential_savings_usd', 0):.2f} USD**.{top_msg} {ctx.get('heatmap_hotspot', '')}"
            )

        if any(w in q for w in ("pronost", "pronóst", "predic", "futur", "próxim", "proxim", "pico", "demanda")) or analysis_mode == "forecast":
            r2_txt = f"R² = {metrics['r2']:.2f} y MAE = {metrics['mae_kwh']:.2f} kWh" if metrics.get("r2") is not None else "línea base estadística"
            return (
                f"Según **{metrics.get('forecast_model', 'Scikit-learn')}** ({r2_txt}), se proyecta un consumo de "
                f"**{forecast.get('predicted_total_kwh', 0):.1f} kWh** para los próximos {forecast.get('horizon_days', 7)} días. "
                f"{forecast.get('peak_alert_message', '')} Se recomienda desplazar cargas no esenciales fuera del bloque Pico (12:00–16:00)."
            )

        if any(w in q for w in ("ahorr", "costo", "dinero", "precio", "tarif", "reduc", "recom", "solar", "roi", "presupuest")) or analysis_mode == "savings":
            total_save_usd = round(sum(r.estimated_savings_usd_month for r in recs), 2)
            total_save_kwh = round(sum(r.estimated_savings_kwh_month for r in recs), 1)
            return (
                f"El gasto del periodo analizado es **${kpis.get('estimated_cost_usd', 0):.2f} USD** "
                f"(proyección mensual ~**${ctx.get('projected_monthly_cost_usd', 0):.2f} USD**, tarifa media ${kpis.get('avg_tariff_usd_kwh', 0.17):.3f}/kWh).\n"
                f"• Aplicando las 3 acciones priorizadas puedes ahorrar aproximadamente **{total_save_kwh:.1f} kWh/mes** "
                f"(**${total_save_usd:.2f} USD/mes**):\n"
                f"1) {recs[0].title} (**${recs[0].estimated_savings_usd_month:.2f} USD/mes**).\n"
                f"2) {recs[1].title} (**${recs[1].estimated_savings_usd_month:.2f} USD/mes**).\n"
                "• Puedes afinar energía solar PV, CAPEX y payback exacto en **Simulador ROI y Comparador**."
            )

        if any(w in q for w in ("zona", "hvac", "circuit", "producc", "servidor", "ilumin")):
            zone_lines = ", ".join(
                f"{z['zona_circuito']}: {z['kwh_consumo']:.1f} kWh ({z['share_pct']:.1f}%)" for z in zones[:5]
            )
            return (
                f"Las zonas de mayor consumo son: **{zone_lines}**. "
                f"El pico máximo de **{kpis.get('peak_demand_kw', 0):.1f} kW** se registró en **{kpis.get('peak_zone', 'N/A')}**."
            )

        if any(w in q for w in ("factor", "potencia", "reactiva", "cos")):
            pf = kpis.get("avg_power_factor")
            if pf is None:
                return "El dataset actual no incluye lecturas de factor de potencia (`factor_potencia`)."
            status_txt = "en rango saludable (>= 0.93)" if pf >= 0.93 else "por debajo de 0.93 con riesgo de penalización reactiva"
            return (
                f"El factor de potencia medio observado es **{pf:.3f}** ({status_txt}). "
                "Llevarlo hacia **0.96** mediante banco de capacitores y mantenimiento reduce recargos reactivos y pérdidas Joule."
            )

        if any(w in q for w in ("temp", "clima", "calor", "humedad", "correl")):
            r_val = kpis.get("thermal_correlation_r")
            return (
                f"La correlación entre temperatura exterior y consumo es **r = {r_val:.2f}**, "
                "lo que confirma impacto directo del clima sobre la carga de climatización."
                if r_val is not None
                else "No se dispuso de variación térmica suficiente para calcular correlación de Pearson."
            )

        return (
            f"**Resumen de '{ctx['dataset_name']}':**\n"
            f"• Consumo total: **{kpis.get('total_kwh', 0):.1f} kWh** (**${kpis.get('estimated_cost_usd', 0):.2f} USD**) "
            f"| Proyección 30 días: ~**${ctx.get('projected_monthly_cost_usd', 0):.2f} USD**.\n"
            f"• Anomalías activas: **{kpis.get('active_anomalies_count', 0)}** ({kpis.get('critical_anomalies_count', 0)} críticas) "
            f"con **{kpis.get('phantom_waste_kwh', 0):.1f} kWh** de consumo fantasma nocturno.\n"
            f"• Ahorro mensual estimado con recomendaciones DataVision AI: **${sum(r.estimated_savings_usd_month for r in recs):.2f} USD/mes**."
        )

    def get_status(self) -> AiStatusResponse:
        """Reporta el proveedor LLM activo y el catálogo de modelos soportados vía OpenRouter."""
        or_configured = bool(settings.openrouter_api_key.strip())
        gem_configured = bool(settings.llm_api_key.strip())
        pref = settings.llm_provider.strip().lower()

        if (pref == "openrouter" or (pref == "auto" and or_configured)) and or_configured:
            active_provider = f"openrouter:{settings.openrouter_model}"
        elif (pref == "gemini" or (pref == "auto" and gem_configured)) and gem_configured:
            active_provider = f"gemini:{settings.llm_model}"
        else:
            active_provider = "datavision-analytical-engine"

        return AiStatusResponse(
            active_provider=active_provider,
            openrouter_configured=or_configured,
            gemini_configured=gem_configured,
            default_model=settings.openrouter_model,
            recommended_models=RECOMMENDED_OPENROUTER_MODELS,
        )

    def test_connection(
        self,
        override_api_key: str | None = None,
        model: str | None = None,
    ) -> AiConnectionTestResponse:
        """Verifica en vivo conectividad y credenciales contra OpenRouter midiendo latencia."""
        api_key = self._resolve_openrouter_key(override_api_key)
        target_model = (model or settings.openrouter_model or "openrouter/free").strip()
        if not api_key:
            return AiConnectionTestResponse(
                connected=False,
                provider="openrouter",
                model_used=target_model,
                latency_ms=0,
                message="No hay clave OPENROUTER_API_KEY configurada en el servidor ni en la cabecera.",
            )

        url = f"{settings.openrouter_base_url.rstrip('/')}/chat/completions"
        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
            "HTTP-Referer": settings.openrouter_site_url,
            "X-Title": settings.openrouter_app_name,
        }
        body = {
            "model": target_model,
            "messages": [{"role": "user", "content": "Responde únicamente: OK"}],
            "max_tokens": 24,
            "temperature": 0.0,
        }
        started = time.perf_counter()
        try:
            with httpx.Client(timeout=15.0) as client:
                resp = client.post(url, headers=headers, json=body)
                latency_ms = int((time.perf_counter() - started) * 1000)
                if resp.status_code in (401, 403):
                    return AiConnectionTestResponse(
                        connected=False,
                        provider="openrouter",
                        model_used=target_model,
                        latency_ms=latency_ms,
                        message="Clave de OpenRouter inválida o sin permisos (HTTP 401/403).",
                    )
                resp.raise_for_status()
                data = resp.json()
            text_out = self._extract_openrouter_content(data)
            used_model = str(data.get("model") or target_model)
            if not text_out:
                return AiConnectionTestResponse(
                    connected=False,
                    provider="openrouter",
                    model_used=used_model,
                    latency_ms=latency_ms,
                    message="OpenRouter respondió sin contenido de texto.",
                )
            return AiConnectionTestResponse(
                connected=True,
                provider=f"openrouter:{used_model}",
                model_used=used_model,
                latency_ms=latency_ms,
                message=f"Conexión exitosa con OpenRouter ({used_model}) en {latency_ms} ms.",
            )
        except Exception as exc:
            latency_ms = int((time.perf_counter() - started) * 1000)
            return AiConnectionTestResponse(
                connected=False,
                provider="openrouter",
                model_used=target_model,
                latency_ms=latency_ms,
                message=f"Error conectando con OpenRouter: {exc}",
            )

    def get_insights(
        self,
        dataset_id: int,
        user_id: int,
        override_api_key: str | None = None,
        override_model: str | None = None,
    ) -> AiInsightsResponse:
        """Genera resumen ejecutivo, recomendaciones cuantificadas e impacto ambiental/económico."""
        dataset, analysis = self.analytics.get_latest_or_run(dataset_id, user_id)
        ctx = self._build_structured_context(dataset, analysis)
        recs = self._build_deterministic_recommendations(ctx)

        prompt = (
            "Eres DataVision AI, analista experto en eficiencia energética.\n"
            "Redacta un resumen ejecutivo claro en 4 viñetas en español usando EXCLUSIVAMENTE los datos reales del JSON siguiente. "
            "No inventes cifras.\n\n"
            f"DATOS:\n{json.dumps(ctx, ensure_ascii=False)}"
        )

        or_key = self._resolve_openrouter_key(override_api_key)
        pref = settings.llm_provider.strip().lower()
        provider = "datavision-analytical-engine"
        summary: str | None = None

        if pref != "local" and or_key and pref in ("auto", "openrouter"):
            or_res = self._call_openrouter_api(
                messages=[
                    {
                        "role": "system",
                        "content": "Eres DataVision AI, experto en auditoría eléctrica y predicción energética. Responde en español con viñetas claras.",
                    },
                    {"role": "user", "content": prompt},
                ],
                api_key=or_key,
                model=override_model,
            )
            if or_res:
                summary, used_model = or_res
                provider = f"openrouter:{used_model}"

        if summary is None and pref != "local" and pref in ("auto", "gemini"):
            llm_summary = self._call_gemini_api(prompt)
            if llm_summary:
                provider = f"gemini:{settings.llm_model}"
                summary = llm_summary

        if summary is None:
            provider = "datavision-analytical-engine"
            summary = self._build_deterministic_summary(ctx)

        total_save_kwh = round(sum(r.estimated_savings_kwh_month for r in recs), 1)
        total_save_usd = round(sum(r.estimated_savings_usd_month for r in recs), 2)
        total_co2_kg = round(sum(r.estimated_co2_reduction_kg for r in recs), 1)

        return AiInsightsResponse(
            dataset_id=dataset.id,
            provider=provider,
            executive_summary=summary,
            recommendations=recs,
            impact_highlights={
                "monthly_savings_usd": total_save_usd,
                "monthly_savings_kwh": total_save_kwh,
                "monthly_co2_reduction_kg": total_co2_kg,
            },
            model_metrics=analysis.model_metrics or {},
            suggested_questions=[
                "¿Dónde está el mayor desperdicio nocturno y cuántas anomalías hay?",
                "¿Cuál es el pronóstico de demanda y próximo pico esperado?",
                "¿Cuánto dinero podríamos ahorrar al mes aplicando las recomendaciones?",
                "¿Qué zona consume más energía y cómo está el factor de potencia?",
            ],
        )

    def chat(
        self,
        dataset_id: int,
        user_id: int,
        req: AiChatRequest,
        override_api_key: str | None = None,
    ) -> AiChatResponse:
        """Responde preguntas en lenguaje natural con contexto multi-turno y OpenRouter."""
        dataset, analysis = self.analytics.get_latest_or_run(dataset_id, user_id)
        ctx = self._build_structured_context(dataset, analysis)
        recs = self._build_deterministic_recommendations(ctx)

        conversation: AiConversation | None = None
        if req.conversation_id is not None:
            conversation = self.db.scalar(
                select(AiConversation).where(
                    AiConversation.id == req.conversation_id,
                    AiConversation.user_id == user_id,
                    AiConversation.dataset_id == dataset.id,
                )
            )
            if not conversation:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Conversación IA no encontrada.",
                )

        mode_instruction = ANALYSIS_MODE_INSTRUCTIONS.get(
            req.analysis_mode, ANALYSIS_MODE_INSTRUCTIONS["general"]
        )
        system_prompt = (
            "Eres DataVision AI, asistente experto de analítica energética.\n"
            f"{mode_instruction}\n"
            "Usa EXCLUSIVAMENTE las cifras del siguiente JSON del dataset (no inventes datos):\n"
            f"{json.dumps(ctx, ensure_ascii=False)}"
        )

        history_msgs = (conversation.messages or [])[-8:] if conversation else []
        openrouter_messages: list[dict[str, str]] = [{"role": "system", "content": system_prompt}]
        for item in history_msgs:
            role_val = str(item.get("role", "user"))
            if role_val in ("user", "assistant"):
                openrouter_messages.append({"role": role_val, "content": str(item.get("content", ""))})
        openrouter_messages.append({"role": "user", "content": req.question.strip()})

        or_key = self._resolve_openrouter_key(override_api_key)
        pref = settings.llm_provider.strip().lower()
        provider = "datavision-analytical-engine"
        answer: str | None = None

        if pref != "local" and or_key and pref in ("auto", "openrouter"):
            or_res = self._call_openrouter_api(
                messages=openrouter_messages,
                api_key=or_key,
                model=req.model,
            )
            if or_res:
                answer, used_model = or_res
                provider = f"openrouter:{used_model}"

        if answer is None and pref != "local" and pref in ("auto", "gemini"):
            gemini_prompt = f"{system_prompt}\n\nPREGUNTA DEL USUARIO:\n{req.question}"
            llm_answer = self._call_gemini_api(gemini_prompt)
            if llm_answer:
                provider = f"gemini:{settings.llm_model}"
                answer = llm_answer

        if answer is None:
            provider = "datavision-analytical-engine"
            answer = self._answer_question_deterministically(
                req.question, ctx, recs, analysis_mode=req.analysis_mode
            )

        now_iso = datetime.now(timezone.utc).isoformat()
        new_entries = [
            {"role": "user", "content": req.question.strip(), "timestamp": now_iso},
            {"role": "assistant", "content": answer, "timestamp": now_iso},
        ]

        if conversation is None:
            conversation = AiConversation(
                user_id=user_id,
                dataset_id=dataset.id,
                title=req.question.strip()[:80],
                messages=new_entries,
                executive_summary=self._build_deterministic_summary(ctx),
                recommendations=[r.model_dump() for r in recs],
            )
        else:
            updated_msgs = list(conversation.messages or []) + new_entries
            conversation.messages = updated_msgs

        self.db.add(conversation)
        self.db.commit()
        self.db.refresh(conversation)

        total_save_kwh = round(sum(r.estimated_savings_kwh_month for r in recs), 1)
        total_save_usd = round(sum(r.estimated_savings_usd_month for r in recs), 2)
        total_co2_kg = round(sum(r.estimated_co2_reduction_kg for r in recs), 1)

        return AiChatResponse(
            conversation_id=conversation.id,
            dataset_id=dataset.id,
            provider=provider,
            answer=answer,
            impact_highlights={
                "monthly_savings_usd": total_save_usd,
                "monthly_savings_kwh": total_save_kwh,
                "monthly_co2_reduction_kg": total_co2_kg,
            },
            suggested_questions=[
                "¿Dónde hay mayor desperdicio nocturno?",
                "¿Cuándo ocurrirá el próximo pico de demanda?",
                "¿Cómo reducir el gasto eléctrico y mejorar el factor de potencia?",
            ],
            messages=[AiChatMessage(**m) for m in (conversation.messages or [])],
        )

    def list_conversations(self, dataset_id: int, user_id: int) -> list[AiConversationSummary]:
        """Lista las conversaciones guardadas de un usuario sobre un dataset."""
        self.analytics.ingestion.get_owned_dataset(dataset_id, user_id)
        convs = list(
            self.db.scalars(
                select(AiConversation)
                .where(AiConversation.dataset_id == dataset_id, AiConversation.user_id == user_id)
                .order_by(AiConversation.created_at.desc(), AiConversation.id.desc())
            )
        )
        return [
            AiConversationSummary(
                id=c.id,
                dataset_id=c.dataset_id,
                title=c.title,
                message_count=len(c.messages or []),
                created_at=c.created_at,
            )
            for c in convs
        ]

    def get_conversation(
        self,
        dataset_id: int,
        conversation_id: int,
        user_id: int,
    ) -> AiChatResponse:
        """Recupera una conversación guardada completa para reanudar el hilo en el frontend."""
        dataset, analysis = self.analytics.get_latest_or_run(dataset_id, user_id)
        conversation = self.db.scalar(
            select(AiConversation).where(
                AiConversation.id == conversation_id,
                AiConversation.dataset_id == dataset.id,
                AiConversation.user_id == user_id,
            )
        )
        if not conversation:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Conversación IA no encontrada.",
            )

        ctx = self._build_structured_context(dataset, analysis)
        recs = self._build_deterministic_recommendations(ctx)
        msgs = [AiChatMessage(**m) for m in (conversation.messages or [])]
        last_answer = msgs[-1].content if msgs else (conversation.executive_summary or "")

        return AiChatResponse(
            conversation_id=conversation.id,
            dataset_id=dataset.id,
            provider="datavision-analytical-engine",
            answer=last_answer,
            impact_highlights={
                "monthly_savings_usd": round(sum(r.estimated_savings_usd_month for r in recs), 2),
                "monthly_savings_kwh": round(sum(r.estimated_savings_kwh_month for r in recs), 1),
                "monthly_co2_reduction_kg": round(sum(r.estimated_co2_reduction_kg for r in recs), 1),
            },
            suggested_questions=[
                "¿Dónde hay mayor desperdicio nocturno?",
                "¿Cuándo ocurrirá el próximo pico de demanda?",
                "¿Cómo reducir el gasto eléctrico y mejorar el factor de potencia?",
            ],
            messages=msgs,
        )
