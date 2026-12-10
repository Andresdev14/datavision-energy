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


class EfficiencyBreakdownItem(BaseModel):
    """Desglose de puntuación por dimensión de eficiencia energética."""

    metric: str
    score: float
    max_score: float
    status: str


class BudgetAlertItem(BaseModel):
    """Alerta operativa o financiera generada sobre el consumo proyectado."""

    level: Literal["ok", "warning", "critical"]
    title: str
    detail: str


class EfficiencyScoreResponse(BaseModel):
    """Índice compuesto de eficiencia energética (0-100) y seguimiento presupuestal."""

    dataset_id: int
    dataset_name: str
    overall_score: float
    grade: Literal["A", "B", "C", "D"]
    monthly_projected_kwh: float
    monthly_projected_cost_usd: float
    monthly_budget_usd: float
    budget_utilization_pct: float
    budget_status: Literal["dentro_presupuesto", "riesgo", "excedido"]
    breakdown: list[EfficiencyBreakdownItem]
    alerts: list[BudgetAlertItem]


class WhatIfSimulationRequest(BaseModel):
    """Parámetros interactivos para simular ahorro energético, solar PV y ROI."""

    night_hvac_reduction_pct: float = Field(default=75.0, ge=0.0, le=100.0)
    peak_load_shift_pct: float = Field(default=30.0, ge=0.0, le=60.0)
    solar_pv_capacity_kwp: float = Field(default=80.0, ge=0.0, le=1000.0)
    target_power_factor: float = Field(default=0.96, ge=0.85, le=1.0)
    capex_investment_usd: float = Field(default=18500.0, ge=0.0, le=1000000.0)


class HourlySimulationPoint(BaseModel):
    """Perfil horario promedio (24h) comparando línea base vs escenario optimizado."""

    hour_label: str
    baseline_kwh: float
    optimized_kwh: float
    solar_offset_kwh: float


class SimulationLeverImpact(BaseModel):
    """Contribución individual de cada palanca de optimización simulada."""

    lever: str
    saved_kwh_month: float
    saved_usd_month: float


class WhatIfSimulationResponse(BaseModel):
    """Resultados financieros, energéticos y ambientales del escenario What-If."""

    dataset_id: int
    baseline_monthly_kwh: float
    projected_monthly_kwh: float
    saved_monthly_kwh: float
    savings_pct: float
    baseline_monthly_cost_usd: float
    projected_monthly_cost_usd: float
    saved_monthly_usd: float
    reactive_penalty_avoided_usd: float
    annual_savings_usd: float
    co2_avoided_monthly_kg: float
    equivalent_trees_planted: int
    payback_months: float | None = None
    roi_3yr_pct: float
    hourly_profile: list[HourlySimulationPoint]
    levers: list[SimulationLeverImpact]


class ZoneComparisonRow(BaseModel):
    """Comparativa de consumo por circuito entre dos datasets o sedes."""

    zona_circuito: str
    dataset_a_kwh: float
    dataset_b_kwh: float
    delta_pct: float


class DatasetComparisonResponse(BaseModel):
    """Benchmarking comparativo entre dos conjuntos de datos o plantas."""

    dataset_a_id: int
    dataset_a_name: str
    dataset_b_id: int
    dataset_b_name: str
    kpis_a: EnergyKpis
    kpis_b: EnergyKpis
    kwh_delta_pct: float
    cost_delta_pct: float
    peak_kw_delta_pct: float
    phantom_waste_delta_pct: float
    efficiency_winner: str
    executive_verdict: str
    zone_comparison: list[ZoneComparisonRow]
