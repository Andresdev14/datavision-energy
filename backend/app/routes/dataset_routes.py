"""Rutas HTTP para importación de datasets CSV/Excel, vista previa y APIs externas."""

from fastapi import APIRouter, Depends, File, Form, Query, UploadFile, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.user import User
from app.routes.auth_routes import get_current_user
from app.schemas.auth_schemas import MessageResponse
from app.schemas.dataset_schemas import (
    DatasetPreviewResponse,
    DatasetResponse,
    DatasetUploadResponse,
    ExternalSyncRequest,
    ExternalSyncResponse,
)
from app.services.ingestion_service import IngestionService

router = APIRouter()


@router.post(
    "/upload",
    response_model=DatasetUploadResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Importar archivo CSV o Excel (.xlsx/.xls)",
)
def upload_dataset(
    file: UploadFile = File(...),
    name: str | None = Form(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> DatasetUploadResponse:
    """Recibe un archivo tabular, valida su estructura y retorna metadatos + primeras 10 filas."""
    service = IngestionService(db)
    dataset, preview = service.ingest_uploaded_file(
        user_id=current_user.id, upload=file, custom_name=name
    )
    return DatasetUploadResponse(
        dataset=DatasetResponse.model_validate(dataset),
        preview=preview,
    )


@router.post(
    "/load-sample",
    response_model=DatasetUploadResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Cargar dataset de demostración de DataVision Energy",
)
def load_sample_dataset(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> DatasetUploadResponse:
    """Carga una copia del dataset horario de Planta Norte con casos realistas de calidad."""
    service = IngestionService(db)
    dataset, preview = service.load_sample_dataset(user_id=current_user.id)
    return DatasetUploadResponse(
        dataset=DatasetResponse.model_validate(dataset),
        preview=preview,
    )


@router.post(
    "/load-benchmark",
    response_model=DatasetUploadResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Cargar segunda sede de demostración para comparativa multi-sede",
)
def load_benchmark_dataset(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> DatasetUploadResponse:
    """Carga una copia del dataset de Sede Logística Sur para benchmarking comparativo."""
    service = IngestionService(db)
    dataset, preview = service.load_benchmark_dataset(user_id=current_user.id)
    return DatasetUploadResponse(
        dataset=DatasetResponse.model_validate(dataset),
        preview=preview,
    )


@router.get(
    "/",
    response_model=list[DatasetResponse],
    status_code=status.HTTP_200_OK,
    summary="Listar conjuntos de datos del usuario autenticado",
)
def list_datasets(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[DatasetResponse]:
    """Devuelve todos los datasets pertenecientes al usuario."""
    datasets = IngestionService(db).list_user_datasets(current_user.id)
    return [DatasetResponse.model_validate(ds) for ds in datasets]


@router.get(
    "/{dataset_id}",
    response_model=DatasetResponse,
    status_code=status.HTTP_200_OK,
    summary="Consultar metadatos y esquema de un dataset",
)
def get_dataset(
    dataset_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> DatasetResponse:
    """Retorna la información estructural de un dataset propio."""
    ds = IngestionService(db).get_owned_dataset(dataset_id, current_user.id)
    return DatasetResponse.model_validate(ds)


@router.get(
    "/{dataset_id}/preview",
    response_model=DatasetPreviewResponse,
    status_code=status.HTTP_200_OK,
    summary="Obtener vista previa paginada del dataset",
)
def preview_dataset(
    dataset_id: int,
    version: str = Query(default="auto", pattern="^(auto|raw|processed)$"),
    limit: int = Query(default=20, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> DatasetPreviewResponse:
    """Devuelve una muestra tabular paginada del archivo crudo o procesado."""
    return IngestionService(db).get_dataset_preview(
        dataset_id=dataset_id,
        user_id=current_user.id,
        version=version,
        limit=limit,
        offset=offset,
    )


@router.post(
    "/{dataset_id}/sync-external",
    response_model=ExternalSyncResponse,
    status_code=status.HTTP_200_OK,
    summary="Enriquecer dataset con Open-Meteo Weather API y tarifas eléctricas",
)
def sync_external_sources(
    dataset_id: int,
    payload: ExternalSyncRequest | None = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ExternalSyncResponse:
    """Completa variables climáticas externas y esquema tarifario horario."""
    req = payload or ExternalSyncRequest()
    return IngestionService(db).sync_external_sources(
        dataset_id=dataset_id,
        user_id=current_user.id,
        req=req,
    )


@router.delete(
    "/{dataset_id}",
    response_model=MessageResponse,
    status_code=status.HTTP_200_OK,
    summary="Eliminar un dataset y sus archivos asociados",
)
def delete_dataset(
    dataset_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> MessageResponse:
    """Borra un dataset propio y sus archivos físicos en disco."""
    IngestionService(db).delete_dataset(dataset_id, current_user.id)
    return MessageResponse(message="Dataset eliminado correctamente.")
