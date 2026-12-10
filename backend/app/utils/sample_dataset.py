"""Generador determinista del dataset realista de demostración de DataVision Energy."""

from pathlib import Path

import numpy as np
import pandas as pd

from app.utils.data_helpers import compute_tariff_band


SAMPLE_FILENAME = "planta_norte_2026_sample.csv"
BENCHMARK_FILENAME = "sede_logistica_sur_2026_sample.csv"


def ensure_sample_energy_csv(samples_dir: Path) -> Path:
    """Crea planta_norte_2026_sample.csv (1,200 lecturas + anomalías/nulos/duplicados) si no existe."""
    samples_dir.mkdir(parents=True, exist_ok=True)
    sample_path = samples_dir / SAMPLE_FILENAME
    if sample_path.exists():
        return sample_path

    rng = np.random.default_rng(2026)
    timestamps = pd.date_range(start="2026-11-09 00:00:00", periods=240, freq="1h")

    zones = [
        ("HVAC Central", 38.0, 1.38),
        ("Producción", 28.0, 1.45),
        ("Servidores TI", 19.0, 1.08),
        ("Iluminación LED", 11.0, 1.12),
        ("Oficinas Admin", 7.0, 1.18),
    ]

    rows: list[dict[str, object]] = []
    for ts in timestamps:
        hour = int(ts.hour)
        weekday = int(ts.weekday())  # 0=Lun .. 6=Dom
        is_weekend = weekday >= 5
        _, tarifa = compute_tariff_band(hour)

        # Curva térmica diaria (máximo ~31 °C a las 14h, mínimo ~18 °C a las 04h)
        temp_c = round(23.5 + 6.5 * np.sin((hour - 8) * np.pi / 12.0) + float(rng.normal(0, 0.7)), 2)
        humedad_pct = round(float(np.clip(74.0 - 1.4 * (temp_c - 18.0) + rng.normal(0, 2.5), 35.0, 92.0)), 1)

        # Ocupación laboral (0% nocturno o fines de semana)
        if is_weekend:
            base_occ = 8.0 if 9 <= hour <= 14 else 0.0
        elif 8 <= hour <= 18:
            base_occ = 82.0 + float(rng.normal(0, 5.0))
        elif hour in (6, 7, 19, 20):
            base_occ = 32.0 + float(rng.normal(0, 4.0))
        else:
            base_occ = 0.0
        base_occ = float(np.clip(base_occ, 0.0, 100.0))

        for zone_name, base_kwh, peak_factor in zones:
            occ = base_occ if zone_name != "Servidores TI" else 100.0

            if zone_name == "Servidores TI":
                kwh = base_kwh + float(rng.normal(0, 0.9))
                fp = 0.98
            elif zone_name == "HVAC Central":
                thermal_load = max(0.0, temp_c - 20.0) * 2.1
                occ_load = (occ / 100.0) * base_kwh
                kwh = 8.0 + occ_load + thermal_load + float(rng.normal(0, 1.8))
                fp = 0.93
                # Consumo fantasma nocturno intencional Mar/Jue/Sáb entre 01:00 y 04:00 con 0% ocupación
                if weekday in (1, 3, 5) and 1 <= hour <= 4:
                    kwh = 61.5 + float(rng.normal(0, 2.0))
                    occ = 0.0
                    fp = 0.81
            elif zone_name == "Producción":
                shift = 1.0 if (not is_weekend and 7 <= hour <= 19) else 0.18
                kwh = base_kwh * shift + float(rng.normal(0, 1.5))
                fp = 0.89 if shift > 0.5 else 0.92
            else:
                shift = max(0.12, occ / 100.0)
                kwh = base_kwh * shift + float(rng.normal(0, 0.7))
                fp = 0.96

            kwh = round(max(1.2, kwh), 2)
            demanda_kw = round(kwh * peak_factor + float(rng.uniform(0.4, 2.5)), 2)
            fp = round(float(np.clip(fp + rng.normal(0, 0.01), 0.78, 0.99)), 2)

            rows.append(
                {
                    "timestamp": ts.strftime("%Y-%m-%d %H:%M:%S"),
                    "sede_id": "PLANTA-NORTE",
                    "zona_circuito": zone_name,
                    "kwh_consumo": kwh,
                    "demanda_kw": demanda_kw,
                    "factor_potencia": fp,
                    "tarifa_usd_kwh": tarifa,
                    "ocupacion_pct": round(occ, 1),
                    "temperatura_c": temp_c,
                    "humedad_pct": humedad_pct,
                }
            )

    df = pd.DataFrame(rows)

    # Inyectar 24 valores faltantes realistas (temperatura_c y factor_potencia)
    null_idx_temp = rng.choice(df.index, size=16, replace=False)
    null_idx_fp = rng.choice(df.index, size=8, replace=False)
    df.loc[null_idx_temp, "temperatura_c"] = np.nan
    df.loc[null_idx_fp, "factor_potencia"] = np.nan

    # Inyectar 5 outliers extremos por fallo de sensor
    outlier_indices = [45, 210, 480, 775, 1020]
    for idx in outlier_indices:
        df.loc[idx, "kwh_consumo"] = round(float(rng.uniform(310.0, 345.0)), 2)
        df.loc[idx, "demanda_kw"] = round(float(rng.uniform(360.0, 410.0)), 2)

    # Inyectar 8 filas duplicadas
    dups = df.iloc[[10, 55, 120, 260, 410, 590, 720, 910]].copy()
    df = pd.concat([df, dups], ignore_index=True)

    df.to_csv(sample_path, index=False, encoding="utf-8")
    return sample_path


def ensure_benchmark_energy_csv(samples_dir: Path) -> Path:
    """Crea sede_logistica_sur_2026_sample.csv para comparativas multi-sede (benchmarking)."""
    samples_dir.mkdir(parents=True, exist_ok=True)
    bench_path = samples_dir / BENCHMARK_FILENAME
    if bench_path.exists():
        return bench_path

    rng = np.random.default_rng(2027)
    timestamps = pd.date_range(start="2026-11-09 00:00:00", periods=240, freq="1h")

    zones = [
        ("Refrigeración Industrial", 42.0, 1.32),
        ("HVAC Central", 22.0, 1.35),
        ("Banda Transportadora", 29.0, 1.48),
        ("Servidores TI", 14.0, 1.07),
        ("Iluminación LED", 13.5, 1.15),
    ]

    rows: list[dict[str, object]] = []
    for ts in timestamps:
        hour = int(ts.hour)
        weekday = int(ts.weekday())
        is_weekend = weekday >= 5
        _, tarifa = compute_tariff_band(hour)

        temp_c = round(25.0 + 5.8 * np.sin((hour - 8) * np.pi / 12.0) + float(rng.normal(0, 0.8)), 2)
        humedad_pct = round(float(np.clip(78.0 - 1.2 * (temp_c - 18.0) + rng.normal(0, 2.5), 40.0, 95.0)), 1)

        if is_weekend:
            base_occ = 20.0 if 7 <= hour <= 15 else 5.0
        elif 6 <= hour <= 20:
            base_occ = 78.0 + float(rng.normal(0, 5.0))
        else:
            base_occ = 12.0
        base_occ = float(np.clip(base_occ, 0.0, 100.0))

        for zone_name, base_kwh, peak_factor in zones:
            occ = base_occ if zone_name not in ("Servidores TI", "Refrigeración Industrial") else 100.0
            if zone_name == "Refrigeración Industrial":
                thermal_load = max(0.0, temp_c - 19.0) * 1.9
                kwh = base_kwh + thermal_load + float(rng.normal(0, 1.4))
                fp = 0.86
                if hour in (1, 2, 3) and weekday in (0, 2, 4):
                    kwh += 18.5
                    fp = 0.82
            elif zone_name == "Banda Transportadora":
                shift = 1.0 if 6 <= hour <= 21 else 0.35
                kwh = base_kwh * shift + float(rng.normal(0, 1.6))
                fp = 0.84 if shift > 0.5 else 0.88
            elif zone_name == "HVAC Central":
                kwh = 10.0 + (occ / 100.0) * base_kwh + max(0.0, temp_c - 21.0) * 1.4 + float(rng.normal(0, 1.2))
                fp = 0.89
            else:
                kwh = base_kwh * max(0.25, occ / 100.0) + float(rng.normal(0, 0.8))
                fp = 0.94

            kwh = round(max(1.5, kwh), 2)
            demanda_kw = round(kwh * peak_factor + float(rng.uniform(0.5, 2.2)), 2)
            fp = round(float(np.clip(fp + rng.normal(0, 0.01), 0.76, 0.99)), 2)

            rows.append(
                {
                    "timestamp": ts.strftime("%Y-%m-%d %H:%M:%S"),
                    "sede_id": "SEDE-SUR-LOGISTICA",
                    "zona_circuito": zone_name,
                    "kwh_consumo": kwh,
                    "demanda_kw": demanda_kw,
                    "factor_potencia": fp,
                    "tarifa_usd_kwh": tarifa,
                    "ocupacion_pct": round(occ, 1),
                    "temperatura_c": temp_c,
                    "humedad_pct": humedad_pct,
                }
            )

    df = pd.DataFrame(rows)
    df.to_csv(bench_path, index=False, encoding="utf-8")
    return bench_path
