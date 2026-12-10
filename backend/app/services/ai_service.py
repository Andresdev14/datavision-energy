"""Servicio de interpretación inteligente, recomendaciones y consultas en lenguaje natural (LLM + respaldo analítico)."""

from datetime import datetime, timezone
import json
from typing import Any

import httpx
from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import settings
from app.models.analysis import AiConversation, AnalysisResult
from app.models.dataset import Dataset
from app.schemas.ai_schemas import (
    AiChatMessage,
    AiChatRequest,
    AiChatResponse,
    AiConversationSummary,
    AiInsightsResponse,
    AiRecommendationItem,
)
from app.services.analytics_service import CO2_KG_PER_KWH, AnalyticsService


class AiService:
    """Genera resúmenes ejecutivos, recomendaciones cuantificadas y chat analítico en español."""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.analytics = AnalyticsService(db)

    @staticmethod
    def _build_structured_context(dataset: Dataset, analysis: AnalysisResult) -> dict[str, Any]:
        kpis = analysis.kpis or {}
        zones = (analysis.series_data or {}).get("zone_breakdown", [])
        tariffs = (analysis.series_data or {}).get("tariff_breakdown", [])
        anomalies = analysis.anomalies or []
        forecast = analysis.forecast or {}
        metrics = analysis.model_metrics or {}
        heatmap = analysis.heatmap_matrix or {}

        return {
            "dataset_name": dataset.name,
            "rows": dataset.row_count,
            "completeness_pct": dataset.completeness_pct,
            "kpis": kpis,
            "top_zones": zones[:3],
            "tariffs": tariffs,
            "top_anomalies": anomalies[:5],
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

        # Recomendación 1: Consumo fantasma o circuito principal
        rec1_kwh = round(max(phantom_kwh * 3.0, total_kwh * 0.08), 1)
        rec1_usd = round(rec1_kwh * avg_tariff, 2)
        recs.append(
            AiRecommendationItem(
                priority=1,
                title=f"Programar apagado automático nocturno en {top_zone}",
                description=(
                    f"Se detectaron {phantom_kwh:.1f} kWh de consumo fantasma en horarios sin ocupación. "
                    f"Automatizar horarios de apagado/setback reduce desperdicio base sin afectar la operación."
                ),
                category="Eficiencia Operativa",
                estimated_savings_kwh_month=rec1_kwh,
                estimated_savings_usd_month=rec1_usd,
                estimated_co2_reduction_kg=round(rec1_kwh * CO2_KG_PER_KWH, 1),
            )
        )

        # Recomendación 2: Gestión de picos tarifarios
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

        # Recomendación 3: Factor de potencia / mantenimiento preventivo
        rec3_kwh = round(max(total_kwh * 0.025, 180.0), 1)
        rec3_usd = round(rec3_kwh * avg_tariff, 2)
        pf_msg = (
            f"El factor de potencia promedio es {avg_pf:.2f}. "
            if avg_pf is not None
            else ""
        )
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
            f"(${kpis.get('estimated_cost_usd', 0):.2f} USD) con un pico máximo de {kpis.get('peak_demand_kw', 0):.1f} kW.\n"
            f"• {top_zone_str}{corr_txt}.\n"
            f"• Isolation Forest identificó {kpis.get('active_anomalies_count', 0)} anomalías "
            f"({kpis.get('critical_anomalies_count', 0)} críticas) y {kpis.get('phantom_waste_kwh', 0):.1f} kWh de consumo fantasma nocturno.\n"
            f"• El modelo predictivo{r2_txt} proyecta {ctx['forecast_summary'].get('predicted_total_kwh', 0):.1f} kWh "
            f"para los próximos {ctx['forecast_summary'].get('horizon_days', 7)} días. "
            f"{ctx['forecast_summary'].get('peak_alert_message', '')}"
        )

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
    def _answer_question_deterministically(question: str, ctx: dict[str, Any], recs: list[AiRecommendationItem]) -> str:
        q = question.lower()
        kpis = ctx["kpis"]
        zones = ctx["top_zones"]
        anomalies = ctx["top_anomalies"]
        forecast = ctx["forecast_summary"]
        metrics = ctx["model_metrics"]

        if any(w in q for w in ("anomal", "fantasma", "desperd", "noche", "nocturn", "raro", "inusual")):
            top_a = anomalies[0] if anomalies else None
            top_msg = (
                f" El evento principal ocurrió el {top_a['timestamp']} en {top_a['zona_circuito']} ({top_a['description']})."
                if top_a
                else ""
            )
            return (
                f"Se detectaron {kpis.get('active_anomalies_count', 0)} anomalías ({kpis.get('critical_anomalies_count', 0)} críticas) "
                f"y {kpis.get('phantom_waste_kwh', 0):.1f} kWh de consumo fantasma nocturno, representando un desperdicio estimado de "
                f"${kpis.get('potential_savings_usd', 0):.2f} USD.{top_msg} {ctx.get('heatmap_hotspot', '')}"
            )

        if any(w in q for w in ("pronost", "pronóst", "predic", "futur", "próxim", "proxim", "pico", "demanda")):
            r2_txt = f"R² = {metrics['r2']:.2f} y MAE = {metrics['mae_kwh']:.2f} kWh" if metrics.get("r2") is not None else "línea base estadística"
            return (
                f"Según {metrics.get('forecast_model', 'Scikit-learn')} ({r2_txt}), se proyecta un consumo de "
                f"{forecast.get('predicted_total_kwh', 0):.1f} kWh para los próximos {forecast.get('horizon_days', 7)} días. "
                f"{forecast.get('peak_alert_message', '')} Se recomienda desplazar cargas no esenciales fuera del bloque Pico (12:00–16:00)."
            )

        if any(w in q for w in ("ahorr", "costo", "dinero", "precio", "tarif", "reduc", "recom")):
            total_save_usd = round(sum(r.estimated_savings_usd_month for r in recs), 2)
            total_save_kwh = round(sum(r.estimated_savings_kwh_month for r in recs), 1)
            return (
                f"El gasto actual del periodo analizado es ${kpis.get('estimated_cost_usd', 0):.2f} USD "
                f"(tarifa promedio ${kpis.get('avg_tariff_usd_kwh', 0.17):.3f}/kWh). "
                f"Aplicando las 3 acciones priorizadas puedes ahorrar aproximadamente {total_save_kwh:.1f} kWh/mes "
                f"(${total_save_usd:.2f} USD/mes): 1) {recs[0].title} (${recs[0].estimated_savings_usd_month:.2f}), "
                f"2) {recs[1].title} (${recs[1].estimated_savings_usd_month:.2f})."
            )

        if any(w in q for w in ("zona", "hvac", "circuit", "producc", "servidor", "ilumin")):
            zone_lines = ", ".join(
                f"{z['zona_circuito']}: {z['kwh_consumo']:.1f} kWh ({z['share_pct']:.1f}%)" for z in zones
            )
            return f"Las zonas de mayor consumo son: {zone_lines}. El pico máximo de {kpis.get('peak_demand_kw', 0):.1f} kW se registró en {kpis.get('peak_zone', 'N/A')}."

        if any(w in q for w in ("temp", "clima", "calor", "humedad", "correl")):
            r_val = kpis.get("thermal_correlation_r")
            r_msg = (
                f"La correlación entre temperatura exterior y consumo es r = {r_val:.2f}, lo que confirma impacto directo del clima sobre la carga de climatización."
                if r_val is not None
                else "No se dispuso de variación térmica suficiente para calcular correlación de Pearson."
            )
            return r_msg

        return (
            f"Resumen de '{ctx['dataset_name']}': consumo total de {kpis.get('total_kwh', 0):.1f} kWh "
            f"(${kpis.get('estimated_cost_usd', 0):.2f} USD), {kpis.get('active_anomalies_count', 0)} anomalías activas "
            f"y ahorro mensual potencial de ${sum(r.estimated_savings_usd_month for r in recs):.2f} USD aplicando las recomendaciones de DataVision AI."
        )

    def get_insights(self, dataset_id: int, user_id: int) -> AiInsightsResponse:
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
        llm_summary = self._call_gemini_api(prompt)
        if llm_summary:
            provider = f"gemini:{settings.llm_model}"
            summary = llm_summary
        else:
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
                "¿Qué zona consume más energía y cómo influye la temperatura?",
            ],
        )

    def chat(self, dataset_id: int, user_id: int, req: AiChatRequest) -> AiChatResponse:
        """Responde preguntas en lenguaje natural y persiste la conversación en AiConversation."""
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

        prompt = (
            "Eres DataVision AI, asistente de analítica energética.\n"
            "Responde en español de forma concisa, accionable y citando cifras exactas del JSON. "
            "No inventes datos fuera del contexto.\n\n"
            f"CONTEXTO DEL DATASET:\n{json.dumps(ctx, ensure_ascii=False)}\n\n"
            f"PREGUNTA DEL USUARIO:\n{req.question}"
        )
        llm_answer = self._call_gemini_api(prompt)
        if llm_answer:
            provider = f"gemini:{settings.llm_model}"
            answer = llm_answer
        else:
            provider = "datavision-analytical-engine"
            answer = self._answer_question_deterministically(req.question, ctx, recs)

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
                "¿Cómo reducir el gasto eléctrico en horas pico?",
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
                "¿Cómo reducir el gasto eléctrico en horas pico?",
            ],
            messages=msgs,
        )
