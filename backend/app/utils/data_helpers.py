"""Utilidades de lectura tabular (CSV/Excel), validación, serialización JSON segura y tarifas."""

from datetime import date, datetime
import math
from pathlib import Path
from typing import Any

from fastapi import HTTPException, status
import numpy as np
import pandas as pd


MAX_UPLOAD_BYTES = 50 * 1024 * 1024  # 50 MB
ALLOWED_EXTENSIONS = {".csv", ".xlsx", ".xls"}

CANONICAL_ENERGY_COLUMNS = [
    "timestamp",
    "sede_id",
    "zona_circuito",
    "kwh_consumo",
    "demanda_kw",
    "factor_potencia",
    "tarifa_usd_kwh",
    "ocupacion_pct",
    "temperatura_c",
    "humedad_pct",
]

DAY_NAMES_ES = [
    "Lunes",
    "Martes",
    "Miércoles",
    "Jueves",
    "Viernes",
    "Sábado",
    "Domingo",
]


def sanitize_value(val: Any) -> Any:
    """Convierte NaN, NaT, ±Inf y tipos NumPy/Pandas a valores JSON seguros."""
    if val is None:
        return None
    if isinstance(val, (float, np.floating)):
        f_val = float(val)
        return None if (math.isnan(f_val) or math.isinf(f_val)) else round(f_val, 6)
    if isinstance(val, (int, np.integer)):
        return int(val)
    if isinstance(val, (bool, np.bool_)):
        return bool(val)
    if isinstance(val, (pd.Timestamp, datetime, date)):
        if pd.isna(val):
            return None
        return val.isoformat()
    try:
        if pd.isna(val):
            return None
    except (TypeError, ValueError):
        pass
    return val


def dataframe_to_records(df: pd.DataFrame) -> list[dict[str, Any]]:
    """Convierte un DataFrame en una lista de diccionarios completamente compatible con JSON."""
    if df.empty:
        return []
    records: list[dict[str, Any]] = []
    for raw_row in df.to_dict(orient="records"):
        clean_row = {str(k): sanitize_value(v) for k, v in raw_row.items()}
        records.append(clean_row)
    return records


def normalize_column_names(df: pd.DataFrame) -> pd.DataFrame:
    """Normaliza encabezados de columnas a snake_case en minúsculas."""
    renamed = {
        col: str(col).strip().lower().replace(" ", "_").replace("-", "_")
        for col in df.columns
    }
    return df.rename(columns=renamed)


def read_tabular_file(file_path: Path) -> pd.DataFrame:
    """Lee archivos CSV (UTF-8/Latin-1, separador ',' o ';') o Excel (.xlsx/.xls)."""
    ext = file_path.suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Formato no soportado '{ext}'. Usa CSV o Excel (.xlsx/.xls).",
        )

    df: pd.DataFrame | None = None
    last_error: Exception | None = None

    if ext == ".csv":
        for encoding in ("utf-8-sig", "utf-8", "latin-1"):
            try:
                df = pd.read_csv(
                    file_path,
                    sep=None,
                    engine="python",
                    encoding=encoding,
                    na_values=["", "NULL", "null", "NaN", "N/A", "NA", "-"],
                )
                break
            except UnicodeDecodeError as exc:
                last_error = exc
            except Exception as exc:
                last_error = exc
                break
    else:
        try:
            df = pd.read_excel(file_path)
        except Exception as exc:
            last_error = exc

    if df is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"No se pudo interpretar el archivo tabular: {last_error}",
        )

    df = normalize_column_names(df)
    if df.empty or len(df.columns) == 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="El archivo importado no contiene filas o columnas válidas.",
        )

    return df


def compute_tariff_band(hour: int) -> tuple[str, float]:
    """Retorna (franja_tarifaria, tarifa_usd_kwh) según franja horaria eléctrica."""
    if 12 <= hour <= 16:
        return "Pico", 0.24
    if (0 <= hour <= 5) or (22 <= hour <= 23):
        return "Valle", 0.11
    return "Llano", 0.17


def detect_semantic_type(series: pd.Series, col_name: str) -> str:
    """Determina si una columna representa fecha/hora, métrica numérica o categoría."""
    if pd.api.types.is_datetime64_any_dtype(series):
        return "datetime"
    if "time" in col_name or "fecha" in col_name or col_name == "date":
        parsed = pd.to_datetime(series.dropna().head(20), errors="coerce")
        if len(parsed) > 0 and parsed.notna().mean() >= 0.7:
            return "datetime"
    if pd.api.types.is_numeric_dtype(series):
        return "numeric"
    return "categorical"


def count_iqr_outliers(series: pd.Series, multiplier: float = 2.5) -> tuple[int, float | None, float | None]:
    """Cuenta valores atípicos con método IQR y retorna (cantidad, limite_inf, limite_sup)."""
    clean = pd.to_numeric(series, errors="coerce").dropna()
    if len(clean) < 4:
        return 0, None, None
    q1 = float(clean.quantile(0.25))
    q3 = float(clean.quantile(0.75))
    iqr = q3 - q1
    if iqr <= 0:
        return 0, None, None
    lower = q1 - multiplier * iqr
    upper = q3 + multiplier * iqr
    outliers = int(((clean < lower) | (clean > upper)).sum())
    return outliers, lower, upper


def count_duplicate_records(df: pd.DataFrame) -> int:
    """Cuenta duplicados por (timestamp, zona_circuito) si existen, o por fila completa."""
    if "timestamp" in df.columns and "zona_circuito" in df.columns:
        return int(df.duplicated(subset=["timestamp", "zona_circuito"], keep="last").sum())
    return int(df.duplicated(keep="last").sum())


def build_schema_summary(df: pd.DataFrame, outlier_multiplier: float = 2.5) -> tuple[dict[str, Any], float]:
    """Construye el resumen estructural de esquema, completitud y calidad del DataFrame."""
    total_rows = int(len(df))
    total_cols = int(len(df.columns))
    total_cells = max(total_rows * total_cols, 1)
    missing_cells = int(df.isna().sum().sum())
    completeness_pct = round(((total_cells - missing_cells) / total_cells) * 100.0, 2)
    duplicate_rows = count_duplicate_records(df)

    outlier_cells = 0
    columns_info: list[dict[str, Any]] = []

    for col in df.columns:
        col_name = str(col)
        series = df[col_name]
        null_count = int(series.isna().sum())
        non_null_count = int(total_rows - null_count)
        null_pct = round((null_count / max(total_rows, 1)) * 100.0, 2)
        sem_type = detect_semantic_type(series, col_name)

        if sem_type == "numeric":
            outliers, _, _ = count_iqr_outliers(series, multiplier=outlier_multiplier)
            outlier_cells += outliers

        samples = [sanitize_value(v) for v in series.dropna().head(3).tolist()]
        columns_info.append(
            {
                "name": col_name,
                "dtype": str(series.dtype),
                "semantic_type": sem_type,
                "non_null_count": non_null_count,
                "null_count": null_count,
                "null_pct": null_pct,
                "sample_values": samples,
            }
        )

    matched = [c for c in CANONICAL_ENERGY_COLUMNS if c in df.columns]
    missing_canonical = [c for c in CANONICAL_ENERGY_COLUMNS if c not in df.columns]

    summary: dict[str, Any] = {
        "total_cells": total_cells,
        "missing_cells": missing_cells,
        "duplicate_rows": duplicate_rows,
        "outlier_cells": outlier_cells,
        "canonical_columns_matched": matched,
        "canonical_columns_missing": missing_canonical,
        "columns": columns_info,
    }
    return summary, completeness_pct
