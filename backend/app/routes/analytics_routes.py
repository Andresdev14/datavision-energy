"""Rutas HTTP para KPIs energéticos, filtros, anomalías IsolationForest y pronóstico Scikit-learn."""

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.user import User
from app.routes.auth_routes import get_current_user
from app.schemas.analytics_schemas import AnalyticsDashboardResponse, AnomalyItem, ForecastSummary
from app.services.analytics_service import AnalyticsService

router = APIRouter()


@router.post(
    "/{dataset_id}/run",
    response_model=AnalyticsDashboardResponse,
    status_code=status.HTTP_200_OK,
    summary="Ejecutar análisis estadístico y modelos ML sobre un dataset",
)
def run_dataset_analysis(
    dataset_id: int,
    horizon_days: int = Query(default=7, ge=1, le=30),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> AnalyticsDashboardResponse:
    """Calcula KPIs, heatmap, anomalías y pronóstico Scikit-learn persistiendo el resultado."""
    return AnalyticsService(db).run_analysis(
        dataset_id=dataset_id,
        user_id=current_user.id,
        horizon_days=horizon_days,
        persist_result=True,
    )


@router.get(
    "/{dataset_id}/dashboard",
    response_model=AnalyticsDashboardResponse,
    status_code=status.HTTP_200_OK,
    summary="Consultar tablero analítico completo con filtros dinámicos",
)
def get_analytics_dashboard(
    dataset_id: int,
    horizon_days: int = Query(default=7, ge=1, le=30),
    start_date: str | None = Query(default=None),
    end_date: str | None = Query(default=None),
    sede_id: str | None = Query(default=None),
    zona_circuito: str | None = Query(default=None),
    franja_tarifaria: str | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> AnalyticsDashboardResponse:
    """Retorna KPIs, tendencia temporal, comparativa por zona, heatmap, anomalías y pronóstico."""
    return AnalyticsService(db).run_analysis(
        dataset_id=dataset_id,
        user_id=current_user.id,
        horizon_days=horizon_days,
        start_date=start_date,
        end_date=end_date,
        sede_id=sede_id,
        zona_circuito=zona_circuito,
        franja_tarifaria=franja_tarifaria,
        persist_result=not any((start_date, end_date, sede_id, zona_circuito, franja_tarifaria)),
    )


@router.get(
    "/{dataset_id}/anomalies",
    response_model=list[AnomalyItem],
    status_code=status.HTTP_200_OK,
    summary="Listar anomalías y consumos fantasma detectados",
)
def get_dataset_anomalies(
    dataset_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[AnomalyItem]:
    """Retorna las anomalías detectadas en el último análisis o lo ejecuta si falta."""
    _, analysis = AnalyticsService(db).get_latest_or_run(dataset_id, current_user.id)
    return [AnomalyItem(**item) for item in (analysis.anomalies or [])]


@router.get(
    "/{dataset_id}/forecast",
    response_model=ForecastSummary,
    status_code=status.HTTP_200_OK,
    summary="Obtener pronóstico de demanda eléctrica a N días",
)
def get_dataset_forecast(
    dataset_id: int,
    horizon_days: int = Query(default=7, ge=1, le=30),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ForecastSummary:
    """Ejecuta o consulta el pronóstico predictivo de demanda para el horizonte indicado."""
    dashboard = AnalyticsService(db).run_analysis(
        dataset_id=dataset_id,
        user_id=current_user.id,
        horizon_days=horizon_days,
        persist_result=False,
    )
    return dashboard.forecast
