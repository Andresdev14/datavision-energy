"""Rutas HTTP para generación, historial y descarga de informes (PDF, XLSX, CSV, JSON)."""

from fastapi import APIRouter, Depends, Query, status
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.user import User
from app.routes.auth_routes import get_current_user
from app.schemas.report_schemas import ReportCreateRequest, ReportItemResponse, ReportListResponse
from app.services.report_service import ReportService

router = APIRouter()


@router.post(
    "/{dataset_id}/generate",
    response_model=ReportItemResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Generar un nuevo informe ejecutivo exportable",
)
def generate_report(
    dataset_id: int,
    payload: ReportCreateRequest | None = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ReportItemResponse:
    """Compila KPIs, anomalías, pronóstico y recomendaciones IA en PDF, XLSX, CSV o JSON."""
    req = payload or ReportCreateRequest()
    return ReportService(db).generate_report(
        dataset_id=dataset_id,
        user_id=current_user.id,
        req=req,
    )


@router.get(
    "/",
    response_model=ReportListResponse,
    status_code=status.HTTP_200_OK,
    summary="Listar historial de informes e indicadores agregados",
)
def list_reports(
    dataset_id: int | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ReportListResponse:
    """Devuelve el historial completo de informes del usuario autenticado."""
    return ReportService(db).list_user_reports(user_id=current_user.id, dataset_id=dataset_id)


@router.get(
    "/{report_id}",
    response_model=ReportItemResponse,
    status_code=status.HTTP_200_OK,
    summary="Consultar detalle de un informe generado",
)
def get_report(
    report_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ReportItemResponse:
    """Retorna la metadata de un informe propio."""
    return ReportService(db).get_report_detail(report_id=report_id, user_id=current_user.id)


@router.get(
    "/{report_id}/download",
    status_code=status.HTTP_200_OK,
    summary="Descargar archivo exportado del informe (PDF / XLSX / CSV / JSON)",
)
def download_report(
    report_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> FileResponse:
    """Entrega el archivo físico generado para descarga directa."""
    report, path, media_type = ReportService(db).get_report_for_download(
        report_id=report_id,
        user_id=current_user.id,
    )
    return FileResponse(
        path=path,
        media_type=media_type,
        filename=f"DataVision_Report_{report.id}.{report.export_format}",
    )
