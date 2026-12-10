"""Contratos Pydantic v2 para analítica energética, anomalías y pronósticos Scikit-learn."""

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field


class EnergyKpis(BaseModel):
    """Indicadores clave de rendimiento energético del periodo analizado."""

    total_kwh: float
    avg_daily_kwh: float
    avg_hourly_kwh: float
    peak_demand_kw: float
    peak_timestamp: str | None = None
    peak_zone: str | None = None
    estimated_cost_usd: float
    avg_tariff_usd_kwh: float
    avg_power_factor: float | None = None
    estimated_co2_kg: float
    phantom_waste_kwh: float
    potential_savings_usd: float
    thermal_correlation_r: float | None = None
    period_delta_pct: float
    active_anomalies_count: int
    critical_anomalies_count: int


class ZoneBreakdownItem(BaseModel):
    """Consumo y eficiencia desglosados por circuito o zona."""

    zona_circuito: str
    kwh_consumo: float
    share_pct: float
    costo_usd: float
    avg_power_factor: float | None = None
    efficiency_tag: str


class AnomalyItem(BaseModel):
    """Anomalía detectada por Isolation Forest o regla estadística."""

    timestamp: str
    zona_circuito: str
    kwh_consumo: float
    demanda_kw: float | None = None
    ocupacion_pct: float | None = None
    severity: Literal["crítica", "advertencia"]
    category: str
    anomaly_score: float
    excess_kwh: float
    estimated_waste_usd: float
    description: str


class ForecastPoint(BaseModel):
    """Punto de pronóstico con intervalo de confianza."""

    timestamp: str
    predicted_kwh: float
    lower_kwh: float
    upper_kwh: float
    is_peak_warning: bool = False


class ForecastSummary(BaseModel):
    """Resumen y serie temporal del pronóstico de demanda Scikit-learn."""

    horizon_days: int
    granularity: str
    predicted_total_kwh: float
    predicted_peak_kw: float
    predicted_peak_timestamp: str | None = None
    peak_alert_message: str
    points: list[ForecastPoint] = Field(default_factory=list)
    daily_points: list[ForecastPoint] = Field(default_factory=list)
    cluster_profiles: list[dict[str, Any]] = Field(default_factory=list)


class HeatmapPayload(BaseModel):
    """Matriz de calor Día de la Semana x Franja Horaria."""

    days: list[str]
    time_blocks: list[str]
    matrix_kwh: list[list[float]]
    hotspot_summary: str


class ModelMetrics(BaseModel):
    """Métricas de evaluación de los modelos analíticos y predictivos."""

    anomaly_model: str
    forecast_model: str
    r2: float | None = None
    mae_kwh: float | None = None
    rmse_kwh: float | None = None
    train_samples: int
    validation_samples: int


class AnalyticsDashboardResponse(BaseModel):
    """Respuesta consolidada para Dashboard principal (02) y Análisis visual (05)."""

    analysis_id: int
    dataset_id: int
    dataset_name: str
    version_analyzed: str
    filters_applied: dict[str, Any]
    kpis: EnergyKpis
    trend_series: list[dict[str, Any]]
    zone_breakdown: list[ZoneBreakdownItem]
    tariff_breakdown: list[dict[str, Any]]
    heatmap: HeatmapPayload
    anomalies: list[AnomalyItem]
    forecast: ForecastSummary
    model_metrics: ModelMetrics
    created_at: datetime
