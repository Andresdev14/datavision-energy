"""Contratos Pydantic v2 para interpretación IA, recomendaciones y chat en lenguaje natural."""

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field


class AiRecommendationItem(BaseModel):
    """Recomendación operativa cuantificada en ahorro energético y económico."""

    priority: int
    title: str
    description: str
    category: str
    estimated_savings_kwh_month: float
    estimated_savings_usd_month: float
    estimated_co2_reduction_kg: float


class AiInsightsResponse(BaseModel):
    """Resumen ejecutivo automático y recomendaciones basadas en los datos analizados."""

    dataset_id: int
    provider: str
    executive_summary: str
    recommendations: list[AiRecommendationItem]
    impact_highlights: dict[str, Any]
    model_metrics: dict[str, Any]
    suggested_questions: list[str]


AiAnalysisMode = Literal["general", "audit", "savings", "forecast", "executive"]


class AiModelOption(BaseModel):
    """Opción de modelo LLM disponible vía OpenRouter."""

    id: str
    label: str
    tier: Literal["free", "pro"]


class AiStatusResponse(BaseModel):
    """Estado de proveedores LLM configurados y catálogo recomendado de OpenRouter."""

    active_provider: str
    openrouter_configured: bool
    gemini_configured: bool
    default_model: str
    recommended_models: list[AiModelOption]


class AiConnectionTestRequest(BaseModel):
    """Parámetros opcionales para probar conectividad con OpenRouter."""

    model: str | None = Field(default=None, max_length=120)


class AiConnectionTestResponse(BaseModel):
    """Resultado de verificación real contra la API de OpenRouter."""

    connected: bool
    provider: str
    model_used: str
    latency_ms: int
    message: str


class AiChatRequest(BaseModel):
    """Consulta del usuario en lenguaje natural sobre su dataset energético."""

    question: str = Field(..., min_length=2, max_length=1500)
    conversation_id: int | None = None
    model: str | None = Field(default=None, max_length=120)
    analysis_mode: AiAnalysisMode = "general"


class AiChatMessage(BaseModel):
    """Mensaje individual dentro de una conversación con DataVision AI."""

    role: Literal["user", "assistant"]
    content: str
    timestamp: str


class AiChatResponse(BaseModel):
    """Respuesta conversacional de DataVision AI con historial actualizado."""

    conversation_id: int
    dataset_id: int
    provider: str
    answer: str
    impact_highlights: dict[str, Any]
    suggested_questions: list[str]
    messages: list[AiChatMessage]


class AiConversationSummary(BaseModel):
    """Resumen de conversación guardada para listado rápido."""

    id: int
    dataset_id: int
    title: str
    message_count: int
    created_at: datetime
