"""Servicio de ingesta de archivos CSV/Excel, vista previa y sincronización con APIs externas."""

from datetime import datetime, timezone
from pathlib import Path
import shutil
from typing import Any
from uuid import uuid4

from fastapi import HTTPException, UploadFile, status
import httpx
import numpy as np
import pandas as pd
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import BASE_DIR, settings
from app.models.dataset import Dataset
from app.schemas.dataset_schemas import (
    DatasetPreviewResponse,
    DatasetResponse,
    ExternalSyncRequest,
    ExternalSyncResponse,
)
from app.utils.data_helpers import (
    ALLOWED_EXTENSIONS,
    MAX_UPLOAD_BYTES,
    build_schema_summary,
    compute_tariff_band,
    dataframe_to_records,
    read_tabular_file,
)
from app.utils.sample_dataset import (
    BENCHMARK_FILENAME,
    SAMPLE_FILENAME,
    ensure_benchmark_energy_csv,
    ensure_sample_energy_csv,
)


class IngestionService:
    """Gestiona la carga, validación, consulta y enriquecimiento de conjuntos de datos."""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.raw_dir = BASE_DIR / "data" / "raw"
        self.samples_dir = BASE_DIR / "data" / "samples"
        self.raw_dir.mkdir(parents=True, exist_ok=True)
        self.samples_dir.mkdir(parents=True, exist_ok=True)

    def get_owned_dataset(self, dataset_id: int, user_id: int) -> Dataset:
        """Obtiene un dataset asegurando que pertenezca al usuario autenticado."""
        dataset = self.db.scalar(
            select(Dataset).where(Dataset.id == dataset_id, Dataset.user_id == user_id)
        )
        if not dataset:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Conjunto de datos no encontrado.",
            )
        return dataset

    def list_user_datasets(self, user_id: int) -> list[Dataset]:
        """Lista todos los datasets del usuario ordenados del más reciente al más antiguo."""
        return list(
            self.db.scalars(
                select(Dataset)
                .where(Dataset.user_id == user_id)
                .order_by(Dataset.created_at.desc(), Dataset.id.desc())
            )
        )

    def ingest_uploaded_file(
        self,
        user_id: int,
        upload: UploadFile,
        custom_name: str | None = None,
    ) -> tuple[Dataset, list[dict[str, Any]]]:
        """Valida, guarda y perfila un archivo CSV o Excel cargado por el usuario."""
        original_name = Path(upload.filename or "dataset.csv").name
        ext = Path(original_name).suffix.lower()
        if ext not in ALLOWED_EXTENSIONS:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Extensión '{ext}' no permitida. Solo se aceptan archivos CSV o Excel (.xlsx/.xls).",
            )

        content = upload.file.read()
        if len(content) == 0:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="El archivo cargado está vacío.",
            )
        if len(content) > MAX_UPLOAD_BYTES:
            raise HTTPException(
                status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                detail="El archivo supera el límite máximo permitido de 50 MB.",
            )

        stored_name = f"u{user_id}_{uuid4().hex[:12]}{ext}"
        dest_path = self.raw_dir / stored_name
        dest_path.write_bytes(content)

        try:
            df = read_tabular_file(dest_path)
        except Exception:
            dest_path.unlink(missing_ok=True)
            raise

        schema_summary, completeness_pct = build_schema_summary(df)
        display_name = (custom_name or original_name).strip()[:200]
        source_type = "csv" if ext == ".csv" else "excel"

        dataset = Dataset(
            user_id=user_id,
            name=display_name,
            source_type=source_type,
            raw_file_path=str(dest_path),
            row_count=int(len(df)),
            column_count=int(len(df.columns)),
            completeness_pct=completeness_pct,
            status="imported",
            schema_summary=schema_summary,
        )
        self.db.add(dataset)
        self.db.commit()
        self.db.refresh(dataset)

        preview = dataframe_to_records(df.head(10))
        return dataset, preview

    def load_sample_dataset(self, user_id: int) -> tuple[Dataset, list[dict[str, Any]]]:
        """Carga en 1 clic una copia del dataset energético de demostración para el usuario."""
        sample_src = ensure_sample_energy_csv(self.samples_dir)
        stored_name = f"u{user_id}_{uuid4().hex[:10]}_{SAMPLE_FILENAME}"
        dest_path = self.raw_dir / stored_name
        shutil.copy2(sample_src, dest_path)

        df = read_tabular_file(dest_path)
        schema_summary, completeness_pct = build_schema_summary(df)

        dataset = Dataset(
            user_id=user_id,
            name="planta_norte_2026_sample.csv",
            source_type="sample_csv",
            raw_file_path=str(dest_path),
            row_count=int(len(df)),
            column_count=int(len(df.columns)),
            completeness_pct=completeness_pct,
            status="imported",
            schema_summary=schema_summary,
        )
        self.db.add(dataset)
        self.db.commit()
        self.db.refresh(dataset)

        preview = dataframe_to_records(df.head(10))
        return dataset, preview

    def load_benchmark_dataset(self, user_id: int) -> tuple[Dataset, list[dict[str, Any]]]:
        """Carga una copia del dataset comparativo de Sede Logística Sur para benchmarking."""
        bench_src = ensure_benchmark_energy_csv(self.samples_dir)
        stored_name = f"u{user_id}_{uuid4().hex[:10]}_{BENCHMARK_FILENAME}"
        dest_path = self.raw_dir / stored_name
        shutil.copy2(bench_src, dest_path)

        df = read_tabular_file(dest_path)
        schema_summary, completeness_pct = build_schema_summary(df)

        dataset = Dataset(
            user_id=user_id,
            name="sede_logistica_sur_2026_sample.csv",
            source_type="benchmark_csv",
            raw_file_path=str(dest_path),
            row_count=int(len(df)),
            column_count=int(len(df.columns)),
            completeness_pct=completeness_pct,
            status="imported",
            schema_summary=schema_summary,
        )
        self.db.add(dataset)
        self.db.commit()
        self.db.refresh(dataset)

        preview = dataframe_to_records(df.head(10))
        return dataset, preview

    def get_dataset_preview(
        self,
        dataset_id: int,
        user_id: int,
        version: str = "auto",
        limit: int = 20,
        offset: int = 0,
    ) -> DatasetPreviewResponse:
        """Retorna una muestra paginada de filas reales del dataset crudo o limpio."""
        dataset = self.get_owned_dataset(dataset_id, user_id)

        use_processed = (
            version == "processed"
            or (version == "auto" and bool(dataset.processed_file_path))
        )
        if use_processed and dataset.processed_file_path and Path(dataset.processed_file_path).exists():
            target_path = Path(dataset.processed_file_path)
            version_used = "processed"
        else:
            target_path = Path(dataset.raw_file_path)
            version_used = "raw"

        if not target_path.exists():
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="No se encontró el archivo físico del dataset.",
            )

        df = read_tabular_file(target_path)
        total_rows = int(len(df))
        slice_df = df.iloc[offset : offset + limit]

        return DatasetPreviewResponse(
            dataset_id=dataset.id,
            version_used=version_used,
            total_rows=total_rows,
            offset=offset,
            limit=limit,
            columns=[str(c) for c in df.columns],
            rows=dataframe_to_records(slice_df),
        )

    def _fetch_open_meteo_hourly(
        self,
        latitude: float,
        longitude: float,
        start_date: str,
        end_date: str,
    ) -> pd.DataFrame | None:
        """Consulta Open-Meteo Forecast/Archive API y retorna DataFrame horario o None si falla."""
        base_url = settings.open_meteo_base_url.rstrip("/")
        # Si el rango termina en el pasado lejano (>5 días), usar archive-api si está disponible
        today_str = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        if end_date < today_str and "open-meteo.com" in base_url:
            endpoint = "https://archive-api.open-meteo.com/v1/archive"
        else:
            endpoint = f"{base_url}/forecast"

        params = {
            "latitude": latitude,
            "longitude": longitude,
            "start_date": start_date,
            "end_date": end_date,
            "hourly": "temperature_2m,relative_humidity_2m",
            "timezone": "auto",
        }

        try:
            with httpx.Client(timeout=6.0) as client:
                resp = client.get(endpoint, params=params)
                resp.raise_for_status()
                payload = resp.json()
            hourly = payload.get("hourly") or {}
            times = hourly.get("time") or []
            temps = hourly.get("temperature_2m") or []
            hums = hourly.get("relative_humidity_2m") or []
            if not times:
                return None
            weather_df = pd.DataFrame(
                {
                    "ts_hour": pd.to_datetime(times, errors="coerce").dt.floor("h"),
                    "ext_temp_c": pd.to_numeric(temps, errors="coerce"),
                    "ext_hum_pct": pd.to_numeric(hums, errors="coerce"),
                }
            ).dropna(subset=["ts_hour"])
            return weather_df.drop_duplicates(subset=["ts_hour"])
        except Exception:
            return None

    def sync_external_sources(
        self,
        dataset_id: int,
        user_id: int,
        req: ExternalSyncRequest,
    ) -> ExternalSyncResponse:
        """Enriquece el dataset crudo con clima horario (Open-Meteo) y tarifas eléctricas."""
        dataset = self.get_owned_dataset(dataset_id, user_id)
        raw_path = Path(dataset.raw_file_path)
        if not raw_path.exists():
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="El archivo físico del dataset no existe.",
            )

        df = read_tabular_file(raw_path)
        weather_source = "not_requested"
        weather_nulls_filled = 0
        tariffs_updated = False

        if "timestamp" not in df.columns:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="El dataset requiere la columna 'timestamp' para sincronizar clima y tarifas.",
            )

        parsed_ts = pd.to_datetime(df["timestamp"], errors="coerce")
        valid_ts = parsed_ts.dropna()
        if valid_ts.empty:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No se encontraron marcas temporales válidas en la columna 'timestamp'.",
            )

        ts_hour = parsed_ts.dt.floor("h")

        if req.sync_weather:
            start_d = valid_ts.min().strftime("%Y-%m-%d")
            end_d = valid_ts.max().strftime("%Y-%m-%d")
            weather_df = self._fetch_open_meteo_hourly(
                req.latitude, req.longitude, start_d, end_d
            )

            if weather_df is not None and not weather_df.empty:
                weather_source = "open-meteo-api"
                lookup = weather_df.set_index("ts_hour")
                mapped_temp = ts_hour.map(lookup["ext_temp_c"])
                mapped_hum = ts_hour.map(lookup["ext_hum_pct"])
            else:
                weather_source = "open-meteo-fallback"
                hours = parsed_ts.dt.hour.fillna(12).astype(float)
                mapped_temp = (23.5 + 6.0 * np.sin((hours - 8.0) * np.pi / 12.0)).round(2)
                mapped_hum = np.clip(74.0 - 1.4 * (mapped_temp - 18.0), 35.0, 92.0).round(1)

            if "temperatura_c" not in df.columns:
                df["temperatura_c"] = mapped_temp
                weather_nulls_filled += int(df["temperatura_c"].notna().sum())
            else:
                missing_mask = df["temperatura_c"].isna()
                before = int(missing_mask.sum())
                df.loc[missing_mask, "temperatura_c"] = mapped_temp[missing_mask]
                after = int(df["temperatura_c"].isna().sum())
                weather_nulls_filled += max(0, before - after)

            if "humedad_pct" not in df.columns:
                df["humedad_pct"] = mapped_hum
            else:
                hum_mask = df["humedad_pct"].isna()
                df.loc[hum_mask, "humedad_pct"] = mapped_hum[hum_mask]

        if req.enrich_tariffs:
            tariffs = parsed_ts.dt.hour.fillna(12).astype(int).map(lambda h: compute_tariff_band(h)[1])
            if "tarifa_usd_kwh" not in df.columns:
                df["tarifa_usd_kwh"] = tariffs
            else:
                t_mask = df["tarifa_usd_kwh"].isna()
                if t_mask.any():
                    df.loc[t_mask, "tarifa_usd_kwh"] = tariffs[t_mask]
                else:
                    df["tarifa_usd_kwh"] = tariffs
            tariffs_updated = True

        # Persistir archivo fuente enriquecido (si era Excel lo normalizamos a CSV fuente para edición rápida)
        if raw_path.suffix.lower() != ".csv":
            new_raw_path = raw_path.with_suffix(".csv")
            df.to_csv(new_raw_path, index=False, encoding="utf-8")
            raw_path.unlink(missing_ok=True)
            dataset.raw_file_path = str(new_raw_path)
        else:
            df.to_csv(raw_path, index=False, encoding="utf-8")

        schema_summary, completeness_pct = build_schema_summary(df)
        schema_summary["external_enrichment"] = {
            "weather_source": weather_source,
            "weather_nulls_filled": weather_nulls_filled,
            "tariffs_updated": tariffs_updated,
            "latitude": req.latitude,
            "longitude": req.longitude,
        }

        dataset.row_count = int(len(df))
        dataset.column_count = int(len(df.columns))
        dataset.completeness_pct = completeness_pct
        dataset.schema_summary = schema_summary
        if dataset.status == "imported":
            dataset.status = "enriched"

        self.db.add(dataset)
        self.db.commit()
        self.db.refresh(dataset)

        return ExternalSyncResponse(
            dataset=DatasetResponse.model_validate(dataset),
            weather_source=weather_source,
            weather_nulls_filled=weather_nulls_filled,
            tariffs_updated=tariffs_updated,
            message=f"Sincronización completada ({weather_source}).",
        )

    def delete_dataset(self, dataset_id: int, user_id: int) -> None:
        """Elimina el registro del dataset y sus archivos asociados del almacenamiento local."""
        dataset = self.get_owned_dataset(dataset_id, user_id)
        for path_str in (dataset.raw_file_path, dataset.processed_file_path):
            if path_str:
                Path(path_str).unlink(missing_ok=True)
        self.db.delete(dataset)
        self.db.commit()
