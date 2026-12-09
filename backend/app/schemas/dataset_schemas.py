"""Contratos Pydantic v2 para importación de datasets, vista previa y fuentes externas."""

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field


class ColumnSchemaInfo(BaseModel):
    """Metadatos estructurales de una columna importada."""

    name: str
    dtype: str
    semantic_type: Literal["datetime", "numeric", "categorical"]
    non_null_count: int
    null_count: int
    null_pct: float
    sample_values: list[Any] = Field(default_factory=list)


class DatasetSchemaSummary(BaseModel):
    """Resumen de validación y calidad del esquema importado."""

    total_cells: int
    missing_cells: int
    duplicate_rows: int
    outlier_cells: int
    canonical_columns_matched: list[str] = Field(default_factory=list)
    canonical_columns_missing: list[str] = Field(default_factory=list)
    columns: list[ColumnSchemaInfo] = Field(default_factory=list)
    external_enrichment: dict[str, Any] | None = None


class DatasetResponse(BaseModel):
    """Representación pública de un dataset registrado en DataVision Energy."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    name: str
    source_type: str
    row_count: int
    column_count: int
    completeness_pct: float
    status: str
    schema_summary: dict[str, Any]
    created_at: datetime


class DatasetPreviewResponse(BaseModel):
    """Muestra tabular paginada de filas reales (crudo o procesado)."""

    dataset_id: int
    version_used: Literal["raw", "processed"]
    total_rows: int
    offset: int
    limit: int
    columns: list[str]
    rows: list[dict[str, Any]]


class DatasetUploadResponse(BaseModel):
    """Respuesta tras importar un archivo CSV/Excel o cargar el dataset de demostración."""

    dataset: DatasetResponse
    preview: list[dict[str, Any]]


class ExternalSyncRequest(BaseModel):
    """Parámetros para enriquecer un dataset con Open-Meteo API y tarifas horarias."""

    latitude: float = Field(default=4.7110, ge=-90.0, le=90.0)
    longitude: float = Field(default=-74.0721, ge=-180.0, le=180.0)
    sync_weather: bool = True
    enrich_tariffs: bool = True


class ExternalSyncResponse(BaseModel):
    """Resultado del enriquecimiento con fuentes externas."""

    dataset: DatasetResponse
    weather_source: str
    weather_nulls_filled: int
    tariffs_updated: bool
    message: str
