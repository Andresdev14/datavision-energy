"""Contratos Pydantic v2 para perfilado de variables y pipeline de limpieza."""

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field


class VariableProfileItem(BaseModel):
    """Estadísticas descriptivas y estado de calidad de una variable."""

    name: str
    dtype: str
    semantic_type: Literal["datetime", "numeric", "categorical"]
    null_count: int
    null_pct: float
    unique_count: int
    mean: float | None = None
    std: float | None = None
    min: float | None = None
    median: float | None = None
    max: float | None = None
    outlier_count: int = 0
    range_or_top: str
    quality_status: str


class DatasetProfileResponse(BaseModel):
    """Diagnóstico completo de calidad del dataset para la pantalla 04."""

    dataset_id: int
    name: str
    status: str
    version_profiled: Literal["raw", "processed"]
    row_count: int
    column_count: int
    completeness_pct: float
    missing_cells_total: int
    duplicate_rows: int
    outlier_cells_total: int
    variables: list[VariableProfileItem]


class CleaningOptionsRequest(BaseModel):
    """Reglas configurables del pipeline de limpieza Pandas/NumPy."""

    impute_missing: bool = True
    numeric_imputation: Literal["interpolate", "median", "mean"] = "interpolate"
    remove_duplicates: bool = True
    handle_outliers: bool = True
    iqr_multiplier: float = Field(default=2.5, ge=1.5, le=5.0)
    normalize_timestamps_and_tariffs: bool = True
    prepare_ml_features: bool = True


class CleaningJobSummary(BaseModel):
    """Registro persistido de una ejecución de limpieza."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    dataset_id: int
    rules_applied: dict[str, Any]
    missing_filled_count: int
    duplicates_removed: int
    outliers_handled: int
    completeness_after: float
    status: str
    created_at: datetime


class CleaningExecutionResponse(BaseModel):
    """Resultado completo tras ejecutar la limpieza del dataset."""

    job: CleaningJobSummary
    rows_before: int
    rows_after: int
    completeness_before: float
    completeness_after: float
    columns_added: list[str]
    preview_after: list[dict[str, Any]]
