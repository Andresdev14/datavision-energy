"""Servicio analítico central: KPIs energéticos, series temporales, heatmap y orquestación ML."""

from pathlib import Path
from typing import Any

from fastapi import HTTPException, status
import numpy as np
import pandas as pd
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.analysis import AnalysisResult
from app.models.dataset import Dataset
from app.schemas.analytics_schemas import AnalyticsDashboardResponse
from app.services.ingestion_service import IngestionService
from app.services.ml_service import MlService
from app.utils.data_helpers import DAY_NAMES_ES, compute_tariff_band, read_tabular_file, sanitize_value


CO2_KG_PER_KWH = 0.37  # Factor medio de emisión eléctrica (kg CO2e / kWh)


class AnalyticsService:
    """Calcula estadísticas, comparativas, mapa de calor y ejecuta modelos Scikit-learn."""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.ingestion = IngestionService(db)

    @staticmethod
    def _resolve_target_column(df: pd.DataFrame) -> str:
        """Determina la variable objetivo energética o la primera columna numérica."""
        if "kwh_consumo" in df.columns:
            return "kwh_consumo"
        for col in df.columns:
            if pd.api.types.is_numeric_dtype(df[col]):
                return str(col)
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="El conjunto de datos no contiene columnas numéricas analizables.",
        )

    @staticmethod
    def _prepare_dataframe_for_analysis(df: pd.DataFrame, target_col: str) -> pd.DataFrame:
        """Asegura tipos limpios en memoria para análisis sin modificar archivos originales."""
        work = df.copy()
        work[target_col] = pd.to_numeric(work[target_col], errors="coerce")
        work = work.dropna(subset=[target_col]).reset_index(drop=True)

        if "timestamp" in work.columns:
            work["_ts"] = pd.to_datetime(work["timestamp"], errors="coerce")
            hours = work["_ts"].dt.hour.fillna(12).astype(int)
            weekdays = work["_ts"].dt.day_of_week.fillna(0).astype(int)
            if "hora" not in work.columns:
                work["hora"] = hours
            if "dia_semana" not in work.columns:
                work["dia_semana"] = weekdays.map(lambda i: DAY_NAMES_ES[i % 7])
            if "franja_tarifaria" not in work.columns:
                work["franja_tarifaria"] = hours.map(lambda h: compute_tariff_band(h)[0])
        else:
            work["_ts"] = pd.NaT
            work["hora"] = 12
            work["dia_semana"] = "Lunes"
            work["franja_tarifaria"] = "Llano"

        if "tarifa_usd_kwh" not in work.columns:
            work["tarifa_usd_kwh"] = work["hora"].map(lambda h: compute_tariff_band(int(h))[1])
        else:
            work["tarifa_usd_kwh"] = pd.to_numeric(work["tarifa_usd_kwh"], errors="coerce").fillna(0.17)

        if "costo_usd" not in work.columns:
            work["costo_usd"] = np.round(work[target_col] * work["tarifa_usd_kwh"], 4)
        else:
            work["costo_usd"] = pd.to_numeric(work["costo_usd"], errors="coerce").fillna(
                work[target_col] * work["tarifa_usd_kwh"]
            )

        if "zona_circuito" not in work.columns:
            work["zona_circuito"] = "General"
        else:
            work["zona_circuito"] = work["zona_circuito"].fillna("General").astype(str)

        return work

    @staticmethod
    def _apply_filters(
        work: pd.DataFrame,
        start_date: str | None = None,
        end_date: str | None = None,
        sede_id: str | None = None,
        zona_circuito: str | None = None,
        franja_tarifaria: str | None = None,
    ) -> pd.DataFrame:
        filtered = work.copy()
        if start_date and "_ts" in filtered.columns and filtered["_ts"].notna().any():
            start_dt = pd.to_datetime(start_date, errors="coerce")
            if pd.notna(start_dt):
                filtered = filtered[filtered["_ts"] >= start_dt]
        if end_date and "_ts" in filtered.columns and filtered["_ts"].notna().any():
            end_dt = pd.to_datetime(end_date, errors="coerce")
            if pd.notna(end_dt):
                # Incluir todo el día final si se pasó solo fecha YYYY-MM-DD
                if len(end_date.strip()) <= 10:
                    end_dt = end_dt + pd.Timedelta(days=1) - pd.Timedelta(seconds=1)
                filtered = filtered[filtered["_ts"] <= end_dt]
        if sede_id and "sede_id" in filtered.columns:
            filtered = filtered[filtered["sede_id"].astype(str) == sede_id]
        if zona_circuito:
            filtered = filtered[filtered["zona_circuito"].astype(str) == zona_circuito]
        if franja_tarifaria:
            filtered = filtered[filtered["franja_tarifaria"].astype(str).str.lower() == franja_tarifaria.lower()]

        if filtered.empty:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="No existen registros que coincidan con los filtros seleccionados.",
            )
        return filtered.reset_index(drop=True)

    @staticmethod
    def _build_heatmap(work: pd.DataFrame, target_col: str) -> dict[str, Any]:
        """Construye matriz 7 días x 6 franjas de 4 horas para visualizar consumo y desperdicio."""
        blocks = ["00–04h", "04–08h", "08–12h", "12–16h", "16–20h", "20–24h"]
        matrix: list[list[float]] = []

        if work["_ts"].notna().any():
            tmp = work.copy()
            tmp["_dow"] = tmp["_ts"].dt.day_of_week.fillna(0).astype(int)
            tmp["_block"] = (tmp["hora"].astype(int) // 4).clip(0, 5)
            grouped = tmp.groupby(["_dow", "_block"])[target_col].mean()
            for d_idx in range(7):
                row_vals = [round(float(grouped.get((d_idx, b_idx), 0.0)), 2) for b_idx in range(6)]
                matrix.append(row_vals)
        else:
            avg_v = round(float(work[target_col].mean()), 2)
            matrix = [[avg_v for _ in range(6)] for _ in range(7)]

        night_vals = [matrix[d][0] for d in range(7)]
        max_night_day = DAY_NAMES_ES[int(np.argmax(night_vals))]
        max_night_val = max(night_vals)
        peak_day_idx, peak_block_idx = np.unravel_index(np.argmax(np.array(matrix)), (7, 6))
        hotspot_summary = (
            f"Mayor intensidad en {DAY_NAMES_ES[int(peak_day_idx)]} ({blocks[int(peak_block_idx)]}: "
            f"{matrix[int(peak_day_idx)][int(peak_block_idx)]:.1f} kWh prom.). "
            f"Consumo nocturno 00–04h más alto el {max_night_day} ({max_night_val:.1f} kWh prom.)."
        )
        return {
            "days": DAY_NAMES_ES,
            "time_blocks": blocks,
            "matrix_kwh": matrix,
            "hotspot_summary": hotspot_summary,
        }

    def run_analysis(
        self,
        dataset_id: int,
        user_id: int,
        horizon_days: int = 7,
        start_date: str | None = None,
        end_date: str | None = None,
        sede_id: str | None = None,
        zona_circuito: str | None = None,
        franja_tarifaria: str | None = None,
        persist_result: bool = True,
    ) -> AnalyticsDashboardResponse:
        """Ejecuta el cálculo completo de KPIs, series, anomalías, pronóstico y lo persiste."""
        dataset = self.ingestion.get_owned_dataset(dataset_id, user_id)

        if dataset.processed_file_path and Path(dataset.processed_file_path).exists():
            source_path = Path(dataset.processed_file_path)
            version_analyzed = "processed"
        else:
            source_path = Path(dataset.raw_file_path)
            version_analyzed = "raw"

        if not source_path.exists():
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Archivo físico del dataset no encontrado.",
            )

        raw_df = read_tabular_file(source_path)
        target_col = self._resolve_target_column(raw_df)
        work = self._prepare_dataframe_for_analysis(raw_df, target_col)

        filters_applied = {
            "start_date": start_date,
            "end_date": end_date,
            "sede_id": sede_id,
            "zona_circuito": zona_circuito,
            "franja_tarifaria": franja_tarifaria,
        }
        has_active_filters = any(v is not None for v in filters_applied.values())
        if has_active_filters:
            work = self._apply_filters(work, **filters_applied)

        # 1. KPIs globales
        total_kwh = round(float(work[target_col].sum()), 2)
        estimated_cost_usd = round(float(work["costo_usd"].sum()), 2)
        avg_tariff = round(float(work["tarifa_usd_kwh"].mean()), 4)
        avg_pf = (
            sanitize_value(float(pd.to_numeric(work["factor_potencia"], errors="coerce").dropna().mean()))
            if "factor_potencia" in work.columns and pd.to_numeric(work["factor_potencia"], errors="coerce").notna().any()
            else None
        )
        if avg_pf is not None:
            avg_pf = round(avg_pf, 3)

        if "demanda_kw" in work.columns and pd.to_numeric(work["demanda_kw"], errors="coerce").notna().any():
            dem_series = pd.to_numeric(work["demanda_kw"], errors="coerce").fillna(work[target_col])
            peak_idx = int(dem_series.idxmax())
            peak_demand_kw = round(float(dem_series.iloc[peak_idx]), 2)
        else:
            peak_idx = int(work[target_col].idxmax())
            peak_demand_kw = round(float(work[target_col].iloc[peak_idx]), 2)

        peak_ts = (
            work["_ts"].iloc[peak_idx].strftime("%Y-%m-%dT%H:%M:%S")
            if pd.notna(work["_ts"].iloc[peak_idx])
            else None
        )
        peak_zone = str(work["zona_circuito"].iloc[peak_idx])

        # Promedios diario / horario y delta de tendencia (segunda mitad vs primera mitad)
        if work["_ts"].notna().any():
            daily_totals = work.groupby(work["_ts"].dt.date)[target_col].sum()
            avg_daily_kwh = round(float(daily_totals.mean()), 2)
            hourly_totals = work.groupby(work["_ts"].dt.floor("h"))[target_col].sum()
            avg_hourly_kwh = round(float(hourly_totals.mean()), 2)
            if len(daily_totals) >= 2:
                half = len(daily_totals) // 2
                first_half = float(daily_totals.iloc[:half].mean())
                second_half = float(daily_totals.iloc[half:].mean())
                period_delta_pct = round(((second_half - first_half) / max(first_half, 1e-6)) * 100.0, 2)
            else:
                period_delta_pct = 0.0
        else:
            avg_daily_kwh = round(total_kwh, 2)
            avg_hourly_kwh = round(float(work[target_col].mean()), 2)
            period_delta_pct = 0.0

        # Correlación térmica Pearson (temperatura_c vs consumo)
        thermal_r: float | None = None
        if "temperatura_c" in work.columns:
            valid_corr = work[[target_col, "temperatura_c"]].apply(pd.to_numeric, errors="coerce").dropna()
            if len(valid_corr) >= 4 and float(valid_corr["temperatura_c"].std()) > 0 and float(valid_corr[target_col].std()) > 0:
                corr_val = float(np.corrcoef(valid_corr[target_col], valid_corr["temperatura_c"])[0, 1])
                thermal_r = sanitize_value(round(corr_val, 3))

        # 2. Serie temporal diaria (para Dashboard y Análisis)
        trend_series: list[dict[str, Any]] = []
        if work["_ts"].notna().any():
            agg_dict: dict[str, Any] = {target_col: "sum", "costo_usd": "sum"}
            if "temperatura_c" in work.columns:
                work["temperatura_c"] = pd.to_numeric(work["temperatura_c"], errors="coerce")
                agg_dict["temperatura_c"] = "mean"
            if "demanda_kw" in work.columns:
                work["demanda_kw"] = pd.to_numeric(work["demanda_kw"], errors="coerce")
                agg_dict["demanda_kw"] = "max"

            daily_df = (
                work.assign(date_key=work["_ts"].dt.strftime("%Y-%m-%d"))
                .groupby("date_key", sort=True)
                .agg(agg_dict)
                .reset_index()
            )
            for row in daily_df.to_dict(orient="records"):
                point: dict[str, Any] = {
                    "date": str(row["date_key"]),
                    "kwh_consumo": round(float(row[target_col]), 2),
                    "costo_usd": round(float(row["costo_usd"]), 2),
                    "temperatura_c": sanitize_value(round(float(row["temperatura_c"]), 1)) if "temperatura_c" in row else None,
                    "demanda_kw": sanitize_value(round(float(row["demanda_kw"]), 2)) if "demanda_kw" in row else None,
                }
                trend_series.append(point)
        else:
            for idx, val in enumerate(work[target_col].tolist()):
                trend_series.append({"date": f"Registro {idx + 1}", "kwh_consumo": round(float(val), 2), "costo_usd": round(float(work["costo_usd"].iloc[idx]), 2)})

        # 3. Desglose por zona / circuito
        zone_agg: dict[str, Any] = {target_col: "sum", "costo_usd": "sum"}
        if "factor_potencia" in work.columns:
            work["factor_potencia"] = pd.to_numeric(work["factor_potencia"], errors="coerce")
            zone_agg["factor_potencia"] = "mean"

        zones_df = work.groupby("zona_circuito", as_index=False).agg(zone_agg).sort_values(target_col, ascending=False)
        zone_breakdown: list[dict[str, Any]] = []
        for row in zones_df.itertuples(index=False):
            zkwh = round(float(getattr(row, target_col)), 2)
            share = round((zkwh / max(total_kwh, 1e-6)) * 100.0, 2)
            zpf = sanitize_value(round(float(row.factor_potencia), 3)) if hasattr(row, "factor_potencia") else None
            if share >= 35.0:
                eff_tag = "Alto impacto · Revisar desperdicio"
            elif zpf is not None and zpf < 0.88:
                eff_tag = "Revisar factor de potencia"
            elif share <= 15.0:
                eff_tag = "Eficiente"
            else:
                eff_tag = "Estable"
            zone_breakdown.append(
                {
                    "zona_circuito": str(row.zona_circuito),
                    "kwh_consumo": zkwh,
                    "share_pct": share,
                    "costo_usd": round(float(row.costo_usd), 2),
                    "avg_power_factor": zpf,
                    "efficiency_tag": eff_tag,
                }
            )

        # 4. Desglose por franja tarifaria
        tar_df = work.groupby("franja_tarifaria", as_index=False).agg({target_col: "sum", "costo_usd": "sum"})
        tariff_breakdown = [
            {
                "franja": str(row.franja_tarifaria),
                "kwh_consumo": round(float(getattr(row, target_col)), 2),
                "share_pct": round((float(getattr(row, target_col)) / max(total_kwh, 1e-6)) * 100.0, 2),
                "costo_usd": round(float(row.costo_usd), 2),
            }
            for row in tar_df.itertuples(index=False)
        ]

        # 5. Mapa de calor y modelos Scikit-learn
        heatmap = self._build_heatmap(work, target_col)
        anomalies = MlService.detect_anomalies(work, target_col)
        forecast, model_metrics = MlService.forecast_demand(work, target_col, horizon_days=horizon_days)

        phantom_waste_kwh = round(
            sum(float(a["excess_kwh"]) for a in anomalies if a["category"] == "Consumo fantasma nocturno"),
            2,
        )
        total_waste_usd = round(sum(float(a["estimated_waste_usd"]) for a in anomalies), 2)
        if total_waste_usd <= 0 and total_kwh > 0:
            total_waste_usd = round(estimated_cost_usd * 0.08, 2)

        kpis = {
            "total_kwh": total_kwh,
            "avg_daily_kwh": avg_daily_kwh,
            "avg_hourly_kwh": avg_hourly_kwh,
            "peak_demand_kw": peak_demand_kw,
            "peak_timestamp": peak_ts,
            "peak_zone": peak_zone,
            "estimated_cost_usd": estimated_cost_usd,
            "avg_tariff_usd_kwh": avg_tariff,
            "avg_power_factor": avg_pf,
            "estimated_co2_kg": round(total_kwh * CO2_KG_PER_KWH, 2),
            "phantom_waste_kwh": phantom_waste_kwh,
            "potential_savings_usd": total_waste_usd,
            "thermal_correlation_r": thermal_r,
            "period_delta_pct": period_delta_pct,
            "active_anomalies_count": len(anomalies),
            "critical_anomalies_count": sum(1 for a in anomalies if a["severity"] == "crítica"),
        }

        series_payload = {
            "trend_series": trend_series,
            "zone_breakdown": zone_breakdown,
            "tariff_breakdown": tariff_breakdown,
            "filters_applied": filters_applied,
            "version_analyzed": version_analyzed,
        }

        if persist_result and not has_active_filters:
            record = AnalysisResult(
                dataset_id=dataset.id,
                kpis=kpis,
                series_data=series_payload,
                anomalies=anomalies,
                forecast=forecast,
                heatmap_matrix=heatmap,
                model_metrics=model_metrics,
            )
            self.db.add(record)
            dataset.status = "analyzed"
            self.db.add(dataset)
            self.db.commit()
            self.db.refresh(record)
            analysis_id = record.id
            created_at = record.created_at
        else:
            from datetime import datetime, timezone

            analysis_id = 0
            created_at = datetime.now(timezone.utc)

        return AnalyticsDashboardResponse(
            analysis_id=analysis_id,
            dataset_id=dataset.id,
            dataset_name=dataset.name,
            version_analyzed=version_analyzed,
            filters_applied=filters_applied,
            kpis=kpis,
            trend_series=trend_series,
            zone_breakdown=zone_breakdown,
            tariff_breakdown=tariff_breakdown,
            heatmap=heatmap,
            anomalies=anomalies,
            forecast=forecast,
            model_metrics=model_metrics,
            created_at=created_at,
        )

    def get_latest_or_run(self, dataset_id: int, user_id: int) -> tuple[Dataset, AnalysisResult]:
        """Obtiene el último análisis guardado en BD o lo ejecuta automáticamente si aún no existe."""
        dataset = self.ingestion.get_owned_dataset(dataset_id, user_id)
        latest = self.db.scalar(
            select(AnalysisResult)
            .where(AnalysisResult.dataset_id == dataset.id)
            .order_by(AnalysisResult.created_at.desc(), AnalysisResult.id.desc())
        )
        if latest:
            return dataset, latest

        self.run_analysis(dataset_id=dataset.id, user_id=user_id, persist_result=True)
        latest = self.db.scalar(
            select(AnalysisResult)
            .where(AnalysisResult.dataset_id == dataset.id)
            .order_by(AnalysisResult.created_at.desc(), AnalysisResult.id.desc())
        )
        assert latest is not None
        return dataset, latest
