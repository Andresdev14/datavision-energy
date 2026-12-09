"""Rutas HTTP para perfilado de variables, limpieza Pandas/NumPy e historial."""

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.user import User
from app.routes.auth_routes import get_current_user
from app.schemas.processing_schemas import (
    CleaningExecutionResponse,
    CleaningJobSummary,
    CleaningOptionsRequest,
    DatasetProfileResponse,
)
from app.services.cleaning_service import CleaningService

router = APIRouter()


@router.get(
    "/{dataset_id}/profile",
    response_model=DatasetProfileResponse,
    status_code=status.HTTP_200_OK,
    summary="Obtener diagnóstico de calidad y perfilado estadístico por variable",
)
def get_dataset_profile(
    dataset_id: int,
    use_processed: bool = Query(default=False),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> DatasetProfileResponse:
    """Calcula nulos, duplicados, outliers y estadísticas descriptivas por columna."""
    return CleaningService(db).profile_dataset(
        dataset_id=dataset_id,
        user_id=current_user.id,
        use_processed=use_processed,
    )


@router.post(
    "/{dataset_id}/clean",
    response_model=CleaningExecutionResponse,
    status_code=status.HTTP_200_OK,
    summary="Ejecutar pipeline de limpieza configurable (Pandas + NumPy)",
)
def clean_dataset(
    dataset_id: int,
    payload: CleaningOptionsRequest | None = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> CleaningExecutionResponse:
    """Limpia nulos, duplicados y outliers de forma idempotente desde el archivo original."""
    options = payload or CleaningOptionsRequest()
    return CleaningService(db).clean_dataset(
        dataset_id=dataset_id,
        user_id=current_user.id,
        options=options,
    )


@router.get(
    "/{dataset_id}/history",
    response_model=list[CleaningJobSummary],
    status_code=status.HTTP_200_OK,
    summary="Consultar historial de limpiezas ejecutadas sobre el dataset",
)
def get_cleaning_history(
    dataset_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[CleaningJobSummary]:
    """Devuelve el registro histórico de trabajos de limpieza aplicados."""
    jobs = CleaningService(db).list_cleaning_jobs(dataset_id, current_user.id)
    return [CleaningJobSummary.model_validate(job) for job in jobs]
