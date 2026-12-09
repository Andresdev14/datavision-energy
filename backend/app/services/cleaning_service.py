"""Servicio de perfilado estadístico y pipeline idempotente de limpieza con Pandas + NumPy."""

from pathlib import Path
from typing import Any

from fastapi import HTTPException, status
import numpy as np
import pandas as pd
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import BASE_DIR
from app.models.dataset import CleaningJob, Dataset
from app.schemas.processing_schemas import (
    CleaningExecutionResponse,
    CleaningJobSummary,
    CleaningOptionsRequest,
    DatasetProfileResponse,
    VariableProfileItem,
)
from app.services.ingestion_service import IngestionService
from app.utils.data_helpers import (
    DAY_NAMES_ES,
    build_schema_summary,
    compute_tariff_band,
    count_duplicate_records,
    count_iqr_outliers,
    dataframe_to_records,
    detect_semantic_type,
    read_tabular_file,
    sanitize_value,
)


class CleaningService:
    """Ejecuta el diagnóstico de calidad y la limpieza configurable de conjuntos de datos."""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.ingestion = IngestionService(db)
        self.processed_dir = BASE_DIR / "data" / "processed"
        self.processed_dir.mkdir(parents=True, exist_ok=True)

    def profile_dataset(
        self,
        dataset_id: int,
        user_id: int,
        use_processed: bool = False,
    ) -> DatasetProfileResponse:
        """Genera estadísticas descriptivas, conteo de nulos, duplicados y outliers por variable."""
        dataset = self.ingestion.get_owned_dataset(dataset_id, user_id)

        if use_processed and dataset.processed_file_path and Path(dataset.processed_file_path).exists():
            target_path = Path(dataset.processed_file_path)
            version_profiled = "processed"
        else:
            target_path = Path(dataset.raw_file_path)
            version_profiled = "raw"

        if not target_path.exists():
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="No se encontró el archivo físico para perfilar.",
            )

        df = read_tabular_file(target_path)
        total_rows = int(len(df))
        total_cols = int(len(df.columns))
        total_cells = max(total_rows * total_cols, 1)
        missing_total = int(df.isna().sum().sum())
        completeness_pct = round(((total_cells - missing_total) / total_cells) * 100.0, 2)
        duplicate_rows = count_duplicate_records(df)

        outlier_total = 0
        variables: list[VariableProfileItem] = []

        for col in df.columns:
            col_name = str(col)
            series = df[col_name]
            null_count = int(series.isna().sum())
            null_pct = round((null_count / max(total_rows, 1)) * 100.0, 2)
            unique_count = int(series.nunique(dropna=True))
            sem_type = detect_semantic_type(series, col_name)

            mean_v = std_v = min_v = med_v = max_v = None
            outliers = 0

            if sem_type == "numeric":
                num_s = pd.to_numeric(series, errors="coerce").dropna()
                if not num_s.empty:
                    mean_v = sanitize_value(float(num_s.mean()))
                    std_v = sanitize_value(float(num_s.std(ddof=0)))
                    min_v = sanitize_value(float(num_s.min()))
                    med_v = sanitize_value(float(num_s.median()))
                    max_v = sanitize_value(float(num_s.max()))
                outliers, _, _ = count_iqr_outliers(series, multiplier=2.5)
                outlier_total += outliers
                range_or_top = (
                    f"μ={round(mean_v, 2)} · [{round(min_v, 2)} – {round(max_v, 2)}]"
                    if mean_v is not None and min_v is not None and max_v is not None
                    else "Sin valores numéricos"
                )
            elif sem_type == "datetime":
                dt_s = pd.to_datetime(series, errors="coerce").dropna()
                if not dt_s.empty:
                    range_or_top = f"{dt_s.min().strftime('%Y-%m-%d')} a {dt_s.max().strftime('%Y-%m-%d')}"
                else:
                    range_or_top = "Sin fechas válidas"
            else:
                mode_vals = series.dropna().astype(str).mode()
                top_val = mode_vals.iloc[0] if not mode_vals.empty else "N/A"
                range_or_top = f"{unique_count} categorías (top: {top_val})"

            if outliers > 0 and null_count > 0:
                q_status = f"{null_count} nulos · {outliers} outliers"
            elif outliers > 0:
                q_status = f"{outliers} outliers"
            elif null_count > 0:
                q_status = f"{null_count} nulos"
            else:
                q_status = "OK"

            variables.append(
                VariableProfileItem(
                    name=col_name,
                    dtype=str(series.dtype),
                    semantic_type=sem_type,
                    null_count=null_count,
                    null_pct=null_pct,
                    unique_count=unique_count,
                    mean=mean_v,
                    std=std_v,
                    min=min_v,
                    median=med_v,
                    max=max_v,
                    outlier_count=outliers,
                    range_or_top=range_or_top,
                    quality_status=q_status,
                )
            )

        return DatasetProfileResponse(
            dataset_id=dataset.id,
            name=dataset.name,
            status=dataset.status,
            version_profiled=version_profiled,
            row_count=total_rows,
            column_count=total_cols,
            completeness_pct=completeness_pct,
            missing_cells_total=missing_total,
            duplicate_rows=duplicate_rows,
            outlier_cells_total=outlier_total,
            variables=variables,
        )

    def clean_dataset(
        self,
        dataset_id: int,
        user_id: int,
        options: CleaningOptionsRequest,
    ) -> CleaningExecutionResponse:
        """Ejecuta el pipeline idempotente de limpieza desde raw_file_path y persiste el CSV limpio."""
        dataset = self.ingestion.get_owned_dataset(dataset_id, user_id)
        raw_path = Path(dataset.raw_file_path)
        if not raw_path.exists():
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="No se encontró el archivo original del dataset.",
            )

        df = read_tabular_file(raw_path)
        original_cols = set(df.columns)
        rows_before = int(len(df))
        total_cells_before = max(rows_before * len(df.columns), 1)
        missing_before = int(df.isna().sum().sum())
        completeness_before = round(((total_cells_before - missing_before) / total_cells_before) * 100.0, 2)

        duplicates_removed = 0
        outliers_handled = 0
        missing_filled_count = 0

        # 1. Ordenamiento y normalización temporal
        has_timestamp = "timestamp" in df.columns
        if options.normalize_timestamps_and_tariffs and has_timestamp:
            df["timestamp"] = pd.to_datetime(df["timestamp"], errors="coerce")
            invalid_ts = int(df["timestamp"].isna().sum())
            if invalid_ts > 0 and invalid_ts < len(df):
                df = df.dropna(subset=["timestamp"])
            df = df.sort_values("timestamp").reset_index(drop=True)

        # 2. Eliminación de duplicados
        if options.remove_duplicates:
            before_dup = len(df)
            if "timestamp" in df.columns and "zona_circuito" in df.columns:
                df = df.drop_duplicates(subset=["timestamp", "zona_circuito"], keep="last")
            else:
                df = df.drop_duplicates(keep="last")
            df = df.reset_index(drop=True)
            duplicates_removed = int(before_dup - len(df))

        # 3. Tratamiento de outliers de sensor con recorte IQR configurable
        if options.handle_outliers:
            outlier_targets = [
                col for col in ("kwh_consumo", "demanda_kw") if col in df.columns
            ]
            if not outlier_targets:
                outlier_targets = [
                    str(c) for c in df.columns if pd.api.types.is_numeric_dtype(df[c])
                ]

            for col in outlier_targets:
                series_num = pd.to_numeric(df[col], errors="coerce")
                count_out, lower, upper = count_iqr_outliers(
                    series_num, multiplier=options.iqr_multiplier
                )
                if count_out > 0 and lower is not None and upper is not None:
                    # Respetar valores positivos en variables físicas de consumo/demanda
                    if col in ("kwh_consumo", "demanda_kw"):
                        lower = max(0.0, lower)
                    clipped = series_num.clip(lower=lower, upper=upper)
                    df[col] = clipped.round(4)
                    outliers_handled += count_out

        # 4. Imputación de valores faltantes (Pandas + NumPy)
        if options.impute_missing:
            missing_before_imp = int(df.isna().sum().sum())
            for col in df.columns:
                col_name = str(col)
                if col_name == "timestamp":
                    continue
                if df[col_name].isna().sum() == 0:
                    continue

                sem_type = detect_semantic_type(df[col_name], col_name)
                if sem_type == "numeric" or pd.api.types.is_numeric_dtype(df[col_name]):
                    num_col = pd.to_numeric(df[col_name], errors="coerce")
                    if options.numeric_imputation == "interpolate":
                        if "zona_circuito" in df.columns and col_name != "zona_circuito":
                            num_col = num_col.groupby(df["zona_circuito"]).transform(
                                lambda s: s.interpolate(method="linear").bfill().ffill()
                            )
                        num_col = num_col.interpolate(method="linear").bfill().ffill()
                    elif options.numeric_imputation == "median":
                        fill_val = float(num_col.median()) if num_col.notna().any() else 0.0
                        num_col = num_col.fillna(fill_val)
                    else:
                        fill_val = float(num_col.mean()) if num_col.notna().any() else 0.0
                        num_col = num_col.fillna(fill_val)
                    df[col_name] = num_col.round(4)
                else:
                    mode_vals = df[col_name].dropna().mode()
                    fill_cat = mode_vals.iloc[0] if not mode_vals.empty else "Sin especificar"
                    df[col_name] = df[col_name].fillna(fill_cat)

            missing_after_imp = int(df.isna().sum().sum())
            missing_filled_count = max(0, missing_before_imp - missing_after_imp)

        # 5. Normalización ISO 8601 + variables derivadas de calendario, tarifa y ML
        if options.normalize_timestamps_and_tariffs and has_timestamp:
            ts_series = pd.to_datetime(df["timestamp"], errors="coerce")
            hours = ts_series.dt.hour.fillna(0).astype(int)
            weekdays = ts_series.dt.day_of_week.fillna(0).astype(int)

            df["hora"] = hours
            df["dia_semana"] = weekdays.map(lambda idx: DAY_NAMES_ES[idx % 7])
            df["es_fin_de_semana"] = (weekdays >= 5).astype(int)
            df["franja_tarifaria"] = hours.map(lambda h: compute_tariff_band(h)[0])

            if "tarifa_usd_kwh" not in df.columns:
                df["tarifa_usd_kwh"] = hours.map(lambda h: compute_tariff_band(h)[1])

            df["timestamp"] = ts_series.dt.strftime("%Y-%m-%dT%H:%M:%S")

        if options.prepare_ml_features and "kwh_consumo" in df.columns and "tarifa_usd_kwh" in df.columns:
            kwh_clean = pd.to_numeric(df["kwh_consumo"], errors="coerce").fillna(0.0)
            tarifa_clean = pd.to_numeric(df["tarifa_usd_kwh"], errors="coerce").fillna(0.17)
            df["costo_usd"] = np.round(kwh_clean * tarifa_clean, 4)

        # Guardar resultado procesado
        processed_path = self.processed_dir / f"dataset_{dataset.id}_cleaned.csv"
        df.to_csv(processed_path, index=False, encoding="utf-8")

        schema_summary, completeness_after = build_schema_summary(
            df, outlier_multiplier=options.iqr_multiplier
        )
        columns_added = [str(c) for c in df.columns if c not in original_cols]

        job = CleaningJob(
            dataset_id=dataset.id,
            rules_applied=options.model_dump(),
            missing_filled_count=missing_filled_count,
            duplicates_removed=duplicates_removed,
            outliers_handled=outliers_handled,
            completeness_after=completeness_after,
            status="completed",
        )
        self.db.add(job)

        dataset.processed_file_path = str(processed_path)
        dataset.row_count = int(len(df))
        dataset.column_count = int(len(df.columns))
        dataset.completeness_pct = completeness_after
        dataset.status = "cleaned"
        dataset.schema_summary = schema_summary
        self.db.add(dataset)

        self.db.commit()
        self.db.refresh(job)

        return CleaningExecutionResponse(
            job=CleaningJobSummary.model_validate(job),
            rows_before=rows_before,
            rows_after=int(len(df)),
            completeness_before=completeness_before,
            completeness_after=completeness_after,
            columns_added=columns_added,
            preview_after=dataframe_to_records(df.head(10)),
        )

    def list_cleaning_jobs(self, dataset_id: int, user_id: int) -> list[CleaningJob]:
        """Retorna el historial de trabajos de limpieza aplicados sobre un dataset."""
        self.ingestion.get_owned_dataset(dataset_id, user_id)
        return list(
            self.db.scalars(
                select(CleaningJob)
                .where(CleaningJob.dataset_id == dataset_id)
                .order_by(CleaningJob.created_at.desc(), CleaningJob.id.desc())
            )
        )
