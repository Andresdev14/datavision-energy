"""Motor de Machine Learning Scikit-learn: detección de anomalías (IsolationForest), pronóstico (GradientBoosting) y clustering (KMeans)."""

from typing import Any

import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.ensemble import GradientBoostingRegressor, IsolationForest
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.preprocessing import StandardScaler

from app.utils.data_helpers import DAY_NAMES_ES, sanitize_value


class MlService:
    """Modelos predictivos y de detección de anomalías sobre series energéticas."""

    @staticmethod
    def detect_anomalies(df: pd.DataFrame, target_col: str) -> list[dict[str, Any]]:
        """Detecta picos atípicos y consumo fantasma nocturno usando IsolationForest o Z-score."""
        if df.empty or target_col not in df.columns:
            return []

        work = df.copy()
        work[target_col] = pd.to_numeric(work[target_col], errors="coerce")
        work = work.dropna(subset=[target_col]).reset_index(drop=True)
        if work.empty:
            return []

        # Preparar features temporales y de contexto si existen
        if "timestamp" in work.columns:
            ts = pd.to_datetime(work["timestamp"], errors="coerce")
            hours = ts.dt.hour.fillna(12).astype(float)
            ts_str = ts.dt.strftime("%Y-%m-%dT%H:%M:%S").fillna(work["timestamp"].astype(str))
        else:
            hours = pd.Series(np.full(len(work), 12.0))
            ts_str = pd.Series([f"Registro #{i + 1}" for i in range(len(work))])

        work["_ts_str"] = ts_str
        work["_hour"] = hours
        work["_hora_sin"] = np.sin(2.0 * np.pi * hours / 24.0)
        work["_hora_cos"] = np.cos(2.0 * np.pi * hours / 24.0)

        feature_cols = [target_col, "_hora_sin", "_hora_cos"]
        if "demanda_kw" in work.columns:
            work["demanda_kw"] = pd.to_numeric(work["demanda_kw"], errors="coerce").fillna(work[target_col])
            feature_cols.append("demanda_kw")
        if "temperatura_c" in work.columns:
            work["temperatura_c"] = pd.to_numeric(work["temperatura_c"], errors="coerce").fillna(24.0)
            feature_cols.append("temperatura_c")
        if "factor_potencia" in work.columns:
            work["factor_potencia"] = pd.to_numeric(work["factor_potencia"], errors="coerce").fillna(0.92)
            feature_cols.append("factor_potencia")
        if "ocupacion_pct" in work.columns:
            occ = pd.to_numeric(work["ocupacion_pct"], errors="coerce").fillna(50.0)
            work["ocupacion_pct"] = occ
            work["_waste_ratio"] = work[target_col] / (occ + 5.0)
            feature_cols.extend(["ocupacion_pct", "_waste_ratio"])

        # Calcular línea base esperada por (zona, hora) o global para cuantificar exceso
        if "zona_circuito" in work.columns:
            work["_zone_str"] = work["zona_circuito"].fillna("General").astype(str)
            baseline = work.groupby(["_zone_str", "_hour"])[target_col].transform("median")
            zone_median = work.groupby("_zone_str")[target_col].transform("median")
            baseline = baseline.fillna(zone_median).fillna(float(work[target_col].median()))
        else:
            work["_zone_str"] = "General"
            baseline = pd.Series(np.full(len(work), float(work[target_col].median())))

        # Modelo IsolationForest cuando hay suficientes observaciones; fallback Z-score en CSV mínimos
        if len(work) >= 24:
            X = work[feature_cols].to_numpy(dtype=float)
            scaler = StandardScaler()
            X_scaled = scaler.fit_transform(X)
            iso = IsolationForest(n_estimators=120, contamination=0.045, random_state=42)
            preds = iso.fit_predict(X_scaled)
            raw_scores = -iso.decision_function(X_scaled)  # mayor = más anómalo
            is_iforest_anomaly = preds == -1
        else:
            vals = work[target_col].to_numpy(dtype=float)
            std_v = float(np.std(vals)) or 1.0
            z_scores = (vals - float(np.mean(vals))) / std_v
            raw_scores = np.abs(z_scores)
            is_iforest_anomaly = raw_scores > 2.2

        # Regla de dominio energético: consumo elevado nocturno sin ocupación
        is_night_phantom = np.zeros(len(work), dtype=bool)
        if "ocupacion_pct" in work.columns:
            occ_vals = work["ocupacion_pct"].to_numpy(dtype=float)
            kwh_vals = work[target_col].to_numpy(dtype=float)
            h_vals = work["_hour"].to_numpy(dtype=float)
            is_night_phantom = (
                (occ_vals <= 10.0)
                & ((h_vals <= 5.0) | (h_vals >= 22.0))
                & (kwh_vals > float(work[target_col].median()) * 1.35)
                & (work["_zone_str"].to_numpy() != "Servidores TI")
            )

        is_low_pf = np.zeros(len(work), dtype=bool)
        if "factor_potencia" in work.columns:
            is_low_pf = work["factor_potencia"].to_numpy(dtype=float) < 0.84

        flagged_mask = is_iforest_anomaly | is_night_phantom
        anomalies: list[dict[str, Any]] = []

        tarifa_series = (
            pd.to_numeric(work["tarifa_usd_kwh"], errors="coerce").fillna(0.17)
            if "tarifa_usd_kwh" in work.columns
            else pd.Series(np.full(len(work), 0.17))
        )

        for idx in np.where(flagged_mask)[0]:
            val_kwh = float(work.loc[idx, target_col])
            base_kwh = float(baseline.iloc[idx])
            excess = max(0.0, val_kwh - base_kwh)
            tarifa = float(tarifa_series.iloc[idx])
            occ_val = sanitize_value(work.loc[idx, "ocupacion_pct"]) if "ocupacion_pct" in work.columns else None
            dem_val = sanitize_value(work.loc[idx, "demanda_kw"]) if "demanda_kw" in work.columns else None
            zone = str(work.loc[idx, "_zone_str"])
            ts_label = str(work.loc[idx, "_ts_str"])
            score = float(raw_scores[idx])

            if is_night_phantom[idx]:
                category = "Consumo fantasma nocturno"
                severity = "crítica"
                excess = max(excess, val_kwh * 0.72)
                desc = f"{zone} operó con {val_kwh:.1f} kWh y {occ_val or 0:.0f}% de ocupación en horario nocturno."
            elif is_low_pf[idx]:
                category = "Factor de potencia degradado"
                severity = "advertencia"
                desc = f"{zone} registró factor de potencia bajo junto a demanda de {dem_val or val_kwh:.1f}."
            else:
                category = "Pico atípico de carga"
                severity = "crítica" if score > 0.12 or excess > base_kwh * 0.5 else "advertencia"
                desc = f"{zone} superó la línea base ({base_kwh:.1f} kWh) alcanzando {val_kwh:.1f} kWh."

            waste_usd = round(excess * tarifa, 2)
            anomalies.append(
                {
                    "timestamp": ts_label,
                    "zona_circuito": zone,
                    "kwh_consumo": round(val_kwh, 2),
                    "demanda_kw": round(float(dem_val), 2) if dem_val is not None else None,
                    "ocupacion_pct": round(float(occ_val), 1) if occ_val is not None else None,
                    "severity": severity,
                    "category": category,
                    "anomaly_score": round(score, 4),
                    "excess_kwh": round(excess, 2),
                    "estimated_waste_usd": waste_usd,
                    "description": desc,
                }
            )

        anomalies.sort(key=lambda item: (item["severity"] == "crítica", item["estimated_waste_usd"], item["anomaly_score"]), reverse=True)
        return anomalies[:25]

    @staticmethod
    def _cluster_daily_profiles(hourly_df: pd.DataFrame, target_col: str) -> list[dict[str, Any]]:
        """Agrupa los días del dataset en perfiles operativos usando KMeans."""
        if len(hourly_df) < 48:
            return []
        pivot = hourly_df.pivot_table(
            index=hourly_df["timestamp"].dt.date,
            columns=hourly_df["timestamp"].dt.hour,
            values=target_col,
            aggfunc="sum",
        ).fillna(0.0)
        if len(pivot) < 3:
            return []

        n_clusters = min(3, len(pivot))
        km = KMeans(n_clusters=n_clusters, n_init=10, random_state=42)
        labels = km.fit_predict(pivot.to_numpy(dtype=float))
        daily_totals = pivot.sum(axis=1).to_numpy(dtype=float)

        profiles: list[dict[str, Any]] = []
        order = np.argsort([daily_totals[labels == c].mean() for c in range(n_clusters)])
        names = ["Perfil Bajo (Fin de Semana / Valle)", "Perfil Laboral Estándar", "Perfil Alta Demanda / Térmico"]
        for rank, c_idx in enumerate(order):
            mask = labels == c_idx
            profiles.append(
                {
                    "cluster_id": int(rank),
                    "label": names[min(rank, len(names) - 1)],
                    "days_count": int(mask.sum()),
                    "avg_daily_kwh": round(float(daily_totals[mask].mean()), 2),
                }
            )
        return profiles

    @classmethod
    def forecast_demand(
        cls,
        df: pd.DataFrame,
        target_col: str,
        horizon_days: int = 7,
    ) -> tuple[dict[str, Any], dict[str, Any]]:
        """Entrena GradientBoostingRegressor sobre serie horaria y proyecta los próximos N días."""
        horizon_days = max(1, min(int(horizon_days), 30))

        # Fallback para datasets sin timestamp o demasiado cortos
        has_ts = "timestamp" in df.columns
        if has_ts:
            work = df.copy()
            work["timestamp"] = pd.to_datetime(work["timestamp"], errors="coerce")
            work[target_col] = pd.to_numeric(work[target_col], errors="coerce")
            work = work.dropna(subset=["timestamp", target_col])
        else:
            work = pd.DataFrame()

        if work.empty or len(work) < 12:
            vals = pd.to_numeric(df[target_col], errors="coerce").dropna() if target_col in df.columns else pd.Series([0.0])
            mean_v = float(vals.mean()) if not vals.empty else 0.0
            std_v = float(vals.std(ddof=0)) if len(vals) > 1 else mean_v * 0.1
            daily_points = [
                {
                    "timestamp": f"Día +{d}",
                    "predicted_kwh": round(mean_v, 2),
                    "lower_kwh": round(max(0.0, mean_v - 1.5 * std_v), 2),
                    "upper_kwh": round(mean_v + 1.5 * std_v, 2),
                    "is_peak_warning": False,
                }
                for d in range(1, horizon_days + 1)
            ]
            forecast = {
                "horizon_days": horizon_days,
                "granularity": "daily_baseline",
                "predicted_total_kwh": round(mean_v * horizon_days, 2),
                "predicted_peak_kw": round(mean_v + std_v, 2),
                "predicted_peak_timestamp": None,
                "peak_alert_message": "Serie corta: pronóstico generado con línea base estadística.",
                "points": daily_points,
                "daily_points": daily_points,
                "cluster_profiles": [],
            }
            metrics = {
                "anomaly_model": "Statistical Z-Score",
                "forecast_model": "Moving Baseline (n < 24h)",
                "r2": None,
                "mae_kwh": None,
                "rmse_kwh": None,
                "train_samples": int(len(vals)),
                "validation_samples": 0,
            }
            return forecast, metrics

        # Agregar a nivel horario para modelar la curva de demanda total de la planta/filtro
        agg_spec: dict[str, Any] = {target_col: "sum"}
        if "temperatura_c" in work.columns:
            work["temperatura_c"] = pd.to_numeric(work["temperatura_c"], errors="coerce")
            agg_spec["temperatura_c"] = "mean"
        if "demanda_kw" in work.columns:
            work["demanda_kw"] = pd.to_numeric(work["demanda_kw"], errors="coerce")
            agg_spec["demanda_kw"] = "max"

        hourly = (
            work.set_index("timestamp")
            .resample("1h")
            .agg(agg_spec)
            .dropna(subset=[target_col])
            .reset_index()
        )
        # Filtrar horas vacías con 0 absoluto si el resample dejó huecos artificiales
        hourly = hourly[hourly[target_col] > 0].reset_index(drop=True)

        if len(hourly) < 24:
            mean_h = float(hourly[target_col].mean()) if not hourly.empty else 0.0
            daily_v = round(mean_h * 24.0, 2)
            daily_points = [
                {
                    "timestamp": f"Día +{d}",
                    "predicted_kwh": daily_v,
                    "lower_kwh": round(daily_v * 0.88, 2),
                    "upper_kwh": round(daily_v * 1.12, 2),
                    "is_peak_warning": False,
                }
                for d in range(1, horizon_days + 1)
            ]
            forecast = {
                "horizon_days": horizon_days,
                "granularity": "daily_baseline",
                "predicted_total_kwh": round(daily_v * horizon_days, 2),
                "predicted_peak_kw": round(mean_h * 1.25, 2),
                "predicted_peak_timestamp": None,
                "peak_alert_message": "Serie horaria menor a 24h: pronóstico basado en promedio horario.",
                "points": daily_points,
                "daily_points": daily_points,
                "cluster_profiles": [],
            }
            metrics = {
                "anomaly_model": "IsolationForest (StandardScaler)",
                "forecast_model": "Hourly Baseline (<24h)",
                "r2": None,
                "mae_kwh": None,
                "rmse_kwh": None,
                "train_samples": int(len(hourly)),
                "validation_samples": 0,
            }
            return forecast, metrics

        # Construir features de serie temporal horaria
        hourly["hour"] = hourly["timestamp"].dt.hour.astype(int)
        hourly["day_of_week"] = hourly["timestamp"].dt.day_of_week.astype(int)
        hourly["is_weekend"] = (hourly["day_of_week"] >= 5).astype(int)
        hourly["hour_sin"] = np.sin(2.0 * np.pi * hourly["hour"] / 24.0)
        hourly["hour_cos"] = np.cos(2.0 * np.pi * hourly["hour"] / 24.0)
        hourly["dow_sin"] = np.sin(2.0 * np.pi * hourly["day_of_week"] / 7.0)
        hourly["dow_cos"] = np.cos(2.0 * np.pi * hourly["day_of_week"] / 7.0)

        has_temp = "temperatura_c" in hourly.columns and hourly["temperatura_c"].notna().any()
        if has_temp:
            hourly["temperatura_c"] = hourly["temperatura_c"].interpolate().bfill().ffill()
        else:
            hourly["temperatura_c"] = 24.0

        # Split temporal 80 / 20 sin fuga de información
        split_idx = max(16, int(len(hourly) * 0.8))
        if split_idx >= len(hourly):
            split_idx = len(hourly) - 4

        train_df = hourly.iloc[:split_idx].copy()
        val_df = hourly.iloc[split_idx:].copy()

        profile_map = train_df.groupby(["is_weekend", "hour"])[target_col].mean().to_dict()
        global_mean = float(train_df[target_col].mean())

        def _attach_profile(frame: pd.DataFrame) -> pd.DataFrame:
            out = frame.copy()
            out["profile_mean"] = [
                profile_map.get((int(w), int(h)), global_mean)
                for w, h in zip(out["is_weekend"], out["hour"])
            ]
            return out

        train_df = _attach_profile(train_df)
        val_df = _attach_profile(val_df)

        feat_cols = [
            "hour",
            "day_of_week",
            "is_weekend",
            "hour_sin",
            "hour_cos",
            "dow_sin",
            "dow_cos",
            "temperatura_c",
            "profile_mean",
        ]

        model = GradientBoostingRegressor(
            n_estimators=150,
            max_depth=4,
            learning_rate=0.07,
            random_state=42,
        )
        model.fit(train_df[feat_cols], train_df[target_col])

        val_preds = model.predict(val_df[feat_cols])
        y_val = val_df[target_col].to_numpy(dtype=float)

        r2_val = sanitize_value(float(r2_score(y_val, val_preds))) if len(y_val) >= 2 else None
        mae_val = sanitize_value(float(mean_absolute_error(y_val, val_preds)))
        rmse_val = sanitize_value(float(np.sqrt(mean_squared_error(y_val, val_preds))))
        resid_std = float(np.std(y_val - val_preds)) if len(y_val) > 1 else (mae_val or 5.0)
        band_margin = max(resid_std * 1.64, global_mean * 0.05)

        # Reentrenar con el 100% de la serie para proyectar los próximos N días
        full_profile = hourly.groupby(["is_weekend", "hour"])[target_col].mean().to_dict()
        temp_by_hour = hourly.groupby("hour")["temperatura_c"].mean().to_dict()
        full_mean = float(hourly[target_col].mean())

        hourly_full = hourly.copy()
        hourly_full["profile_mean"] = [
            full_profile.get((int(w), int(h)), full_mean)
            for w, h in zip(hourly_full["is_weekend"], hourly_full["hour"])
        ]
        final_model = GradientBoostingRegressor(
            n_estimators=160,
            max_depth=4,
            learning_rate=0.07,
            random_state=42,
        )
        final_model.fit(hourly_full[feat_cols], hourly_full[target_col])

        last_ts = hourly["timestamp"].max()
        future_ts = pd.date_range(start=last_ts + pd.Timedelta(hours=1), periods=horizon_days * 24, freq="1h")
        fut = pd.DataFrame({"timestamp": future_ts})
        fut["hour"] = fut["timestamp"].dt.hour.astype(int)
        fut["day_of_week"] = fut["timestamp"].dt.day_of_week.astype(int)
        fut["is_weekend"] = (fut["day_of_week"] >= 5).astype(int)
        fut["hour_sin"] = np.sin(2.0 * np.pi * fut["hour"] / 24.0)
        fut["hour_cos"] = np.cos(2.0 * np.pi * fut["hour"] / 24.0)
        fut["dow_sin"] = np.sin(2.0 * np.pi * fut["day_of_week"] / 7.0)
        fut["dow_cos"] = np.cos(2.0 * np.pi * fut["day_of_week"] / 7.0)
        fut["temperatura_c"] = fut["hour"].map(lambda h: float(temp_by_hour.get(h, 24.0)))
        fut["profile_mean"] = [
            full_profile.get((int(w), int(h)), full_mean)
            for w, h in zip(fut["is_weekend"], fut["hour"])
        ]

        fut["predicted_kwh"] = np.clip(final_model.predict(fut[feat_cols]), 0.5, None)
        fut["lower_kwh"] = np.clip(fut["predicted_kwh"] - band_margin, 0.0, None)
        fut["upper_kwh"] = fut["predicted_kwh"] + band_margin

        # Umbral de alerta de pico proyectado (percentil 92 del histórico horario)
        peak_threshold_kwh = float(hourly[target_col].quantile(0.92))
        fut["is_peak_warning"] = fut["predicted_kwh"] >= peak_threshold_kwh

        # Ratio demanda_kw / kwh histórico para estimar pico proyectado en kW
        if "demanda_kw" in hourly.columns and hourly["demanda_kw"].notna().any():
            kw_ratio = float((hourly["demanda_kw"] / hourly[target_col].replace(0, np.nan)).median())
            if not np.isfinite(kw_ratio) or kw_ratio <= 0:
                kw_ratio = 1.18
        else:
            kw_ratio = 1.18

        peak_idx = int(fut["predicted_kwh"].idxmax())
        peak_hour_kwh = float(fut.loc[peak_idx, "predicted_kwh"])
        predicted_peak_kw = round(peak_hour_kwh * kw_ratio, 2)
        peak_dt = pd.Timestamp(fut.loc[peak_idx, "timestamp"])
        peak_day_name = DAY_NAMES_ES[int(peak_dt.day_of_week)]
        peak_ts_str = peak_dt.strftime("%Y-%m-%dT%H:%M:%S")

        hourly_points = [
            {
                "timestamp": pd.Timestamp(row.timestamp).strftime("%Y-%m-%dT%H:%M:%S"),
                "predicted_kwh": round(float(row.predicted_kwh), 2),
                "lower_kwh": round(float(row.lower_kwh), 2),
                "upper_kwh": round(float(row.upper_kwh), 2),
                "is_peak_warning": bool(row.is_peak_warning),
            }
            for row in fut.itertuples(index=False)
        ]

        fut["date_key"] = fut["timestamp"].dt.strftime("%Y-%m-%d")
        daily_agg = (
            fut.groupby("date_key", sort=True)
            .agg(
                predicted_kwh=("predicted_kwh", "sum"),
                lower_kwh=("lower_kwh", "sum"),
                upper_kwh=("upper_kwh", "sum"),
                is_peak_warning=("is_peak_warning", "any"),
            )
            .reset_index()
        )
        daily_points = [
            {
                "timestamp": str(row.date_key),
                "predicted_kwh": round(float(row.predicted_kwh), 2),
                "lower_kwh": round(float(row.lower_kwh), 2),
                "upper_kwh": round(float(row.upper_kwh), 2),
                "is_peak_warning": bool(row.is_peak_warning),
            }
            for row in daily_agg.itertuples(index=False)
        ]

        clusters = cls._cluster_daily_profiles(hourly, target_col)

        forecast = {
            "horizon_days": horizon_days,
            "granularity": "hourly_and_daily",
            "predicted_total_kwh": round(float(fut["predicted_kwh"].sum()), 2),
            "predicted_peak_kw": predicted_peak_kw,
            "predicted_peak_timestamp": peak_ts_str,
            "peak_alert_message": (
                f"Pico proyectado de {predicted_peak_kw:.1f} kW el {peak_day_name} "
                f"{peak_dt.strftime('%d/%m')} a las {peak_dt.strftime('%H:%M')}."
            ),
            "points": hourly_points,
            "daily_points": daily_points,
            "cluster_profiles": clusters,
        }
        metrics = {
            "anomaly_model": "IsolationForest (StandardScaler)",
            "forecast_model": "GradientBoostingRegressor (Scikit-learn)",
            "r2": round(float(r2_val), 4) if r2_val is not None else None,
            "mae_kwh": round(float(mae_val), 2) if mae_val is not None else None,
            "rmse_kwh": round(float(rmse_val), 2) if rmse_val is not None else None,
            "train_samples": int(len(train_df)),
            "validation_samples": int(len(val_df)),
        }
        return forecast, metrics
