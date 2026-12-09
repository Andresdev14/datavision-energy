"""Contratos Pydantic v2 para generación, historial y exportación de informes."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


class ReportCreateRequest(BaseModel):
    """Parámetros de generación de un nuevo informe ejecutivo exportable."""

    title: str | None = Field(default=None, max_length=220)
    export_format: Literal["pdf", "xlsx", "csv", "json"] = "pdf"
    sections_included: list[str] = Field(
        default_factory=lambda: ["kpis", "zones", "anomalies", "forecast", "ai_recommendations"]
    )


class ReportItemResponse(BaseModel):
    """Metadata de un informe generado y almacenado en historial."""

    id: int
    report_code: str
    dataset_id: int
    dataset_name: str
    title: str
    model_summary: str
    export_format: str
    sections_included: list[str]
    status: str
    created_at: datetime


class ReportListResponse(BaseModel):
    """Listado e indicadores agregados para la pantalla 07 (Informes e historial)."""

    total_reports: int
    documented_savings_usd: float
    last_export_format: str | None = None
    last_export_at: datetime | None = None
    items: list[ReportItemResponse]
