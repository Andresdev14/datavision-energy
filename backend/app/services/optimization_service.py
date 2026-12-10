"""Servicio de optimización energética, score A-D, simulador What-If/ROI y benchmarking multi-sede."""

import math
from pathlib import Path

from fastapi import HTTPException, status
import numpy as np
import pandas as pd
from sqlalchemy.orm import Session

from app.schemas.analytics_schemas import (
    BudgetAlertItem,
    DatasetComparisonResponse,
    EfficiencyBreakdownItem,
    EfficiencyScoreResponse,
    HourlySimulationPoint,
    SimulationLeverImpact,
    WhatIfSimulationRequest,
    WhatIfSimulationResponse,
    ZoneComparisonRow,
)
from app.services.analytics_service import CO2_KG_PER_KWH, AnalyticsService
from app.services.ingestion_service import IngestionService
from app.utils.data_helpers import read_tabular_file


class OptimizationService:
    """Calcula calificación de eficiencia, simulaciones financieras What-If y comparativas."""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.analytics = AnalyticsService(db)
        self.ingestion = IngestionService(db)

    def _load_prepared_dataframe(self, dataset_id: int, user_id: int) -> tuple[pd.DataFrame, str]:
        dataset = self.ingestion.get_owned_dataset(dataset_id, user_id)
        if dataset.processed_file_path and Path(dataset.processed_file_path).exists():
            source_path = Path(dataset.processed_file_path)
        else:
            source_path = Path(dataset.raw_file_path)

        if not source_path.exists():
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Archivo físico del dataset no encontrado.",
            )

        raw_df = read_tabular_file(source_path)
        target_col = self.analytics._resolve_target_column(raw_df)
        work = self.analytics._prepare_dataframe_for_analysis(raw_df, target_col)
        return work, target_col

    def get_efficiency_score(
        self,
        dataset_id: int,
        user_id: int,
        monthly_budget_usd: float = 3500.0,
    ) -> EfficiencyScoreResponse:
        """Calcula un índice compuesto (0-100, Grado A-D) y alertas frente al presupuesto."""
        dash = self.analytics.run_analysis(
            dataset_id=dataset_id,
            user_id=user_id,
            horizon_days=7,
            persist_result=False,
        )
        kpis = dash.kpis
        total_kwh = max(kpis.total_kwh, 1e-6)

        # 1. Control de carga fantasma nocturna (25 pts)
        waste_ratio = kpis.phantom_waste_kwh / total_kwh
        night_score = round(max(0.0, min(25.0, 25.0 - waste_ratio * 190.0)), 1)

        # 2. Factor de potencia (25 pts)
        pf = kpis.avg_power_factor if kpis.avg_power_factor is not None else 0.92
        pf_score = round(max(0.0, min(25.0, ((pf - 0.78) / (0.96 - 0.78)) * 25.0)), 1)

        # 3. Gestión de franja Pico (25 pts)
        pico_row = next(
            (t for t in dash.tariff_breakdown if str(t.get("franja", "")).lower() == "pico"),
            None,
        )
        pico_share = float(pico_row.get("share_pct", 25.0)) if pico_row else 25.0
        peak_score = round(max(0.0, min(25.0, 25.0 - max(0.0, pico_share - 20.0) * 0.65)), 1)

        # 4. Estabilidad operativa (anomalías críticas, 25 pts)
        stability_score = round(max(0.0, 25.0 - kpis.critical_anomalies_count * 1.1), 1)

        overall = round(night_score + pf_score + peak_score + stability_score, 1)
        if overall >= 85.0:
            grade = "A"
        elif overall >= 70.0:
            grade = "B"
        elif overall >= 55.0:
            grade = "C"
        else:
            grade = "D"

        # Proyección mensual de 30 días basada en la tasa diaria observada
        days_count = max(len(dash.trend_series), 1)
        daily_cost = kpis.estimated_cost_usd / days_count
        monthly_projected_kwh = round(kpis.avg_daily_kwh * 30.0, 2)
        monthly_projected_cost = round(daily_cost * 30.0, 2)
        utilization_pct = round((monthly_projected_cost / max(monthly_budget_usd, 1.0)) * 100.0, 1)

        if utilization_pct <= 90.0:
            budget_status = "dentro_presupuesto"
        elif utilization_pct <= 100.0:
            budget_status = "riesgo"
        else:
            budget_status = "excedido"

        breakdown = [
            EfficiencyBreakdownItem(
                metric="Control de Carga Nocturna",
                score=night_score,
                max_score=25.0,
                status="Óptimo" if night_score >= 19 else "Desperdicio detectable",
            ),
            EfficiencyBreakdownItem(
                metric="Calidad de Energía (cos φ)",
                score=pf_score,
                max_score=25.0,
                status="Óptimo" if pf >= 0.93 else "Riesgo recargo reactivo",
            ),
            EfficiencyBreakdownItem(
                metric="Gestión Horario Pico",
                score=peak_score,
                max_score=25.0,
                status="Balanceado" if pico_share <= 32 else "Alta exposición Pico",
            ),
            EfficiencyBreakdownItem(
                metric="Estabilidad Operativa",
                score=stability_score,
                max_score=25.0,
                status="Estable" if kpis.critical_anomalies_count <= 3 else "Múltiples alertas críticas",
            ),
        ]

        alerts: list[BudgetAlertItem] = []
        if budget_status == "excedido":
            alerts.append(
                BudgetAlertItem(
                    level="critical",
                    title="Presupuesto mensual proyectado excedido",
                    detail=(
                        f"El gasto mensual proyectado (${monthly_projected_cost:,.2f}) supera en "
                        f"{utilization_pct - 100.0:.1f}% la meta de ${monthly_budget_usd:,.2f} USD."
                    ),
                )
            )
        elif budget_status == "riesgo":
            alerts.append(
                BudgetAlertItem(
                    level="warning",
                    title="Presupuesto mensual al límite",
                    detail=f"Uso proyectado del {utilization_pct:.1f}% sobre el presupuesto definido.",
                )
            )
        else:
            alerts.append(
                BudgetAlertItem(
                    level="ok",
                    title="Presupuesto mensual controlado",
                    detail=f"Proyección de consumo dentro del umbral ({utilization_pct:.1f}% utilizado).",
                )
            )

        if kpis.phantom_waste_kwh > 0:
            alerts.append(
                BudgetAlertItem(
                    level="warning" if kpis.phantom_waste_kwh < 500 else "critical",
                    title="Carga fantasma nocturna activa",
                    detail=f"Se acumulan {kpis.phantom_waste_kwh:.1f} kWh en franjas de baja ocupación.",
                )
            )

        return EfficiencyScoreResponse(
            dataset_id=dash.dataset_id,
            dataset_name=dash.dataset_name,
            overall_score=overall,
            grade=grade,
            monthly_projected_kwh=monthly_projected_kwh,
            monthly_projected_cost_usd=monthly_projected_cost,
            monthly_budget_usd=round(monthly_budget_usd, 2),
            budget_utilization_pct=utilization_pct,
            budget_status=budget_status,
            breakdown=breakdown,
            alerts=alerts,
        )

    def simulate_what_if(
        self,
        dataset_id: int,
        user_id: int,
        req: WhatIfSimulationRequest,
    ) -> WhatIfSimulationResponse:
        """Simula el impacto energético, financiero, solar y ROI a 3 años sobre la curva real."""
        work, target_col = self._load_prepared_dataframe(dataset_id, user_id)

        if work["_ts"].notna().any():
            num_days = max(int(work["_ts"].dt.date.nunique()), 1)
        else:
            num_days = max(len(work) // 24, 1)
        month_scale = 30.0 / float(num_days)

        # Perfil horario base agregado por hora del día (total diario promedio por hora)
        hourly_kwh = (
            work.groupby("hora")[target_col].sum().reindex(range(24), fill_value=0.0) / float(num_days)
        )
        hourly_cost = (
            work.groupby("hora")["costo_usd"].sum().reindex(range(24), fill_value=0.0) / float(num_days)
        )

        # Fracción nocturna reducible (00:00 - 05:59) estimando 35% de carga ociosa/HVAC nocturna
        night_hours = [0, 1, 2, 3, 4, 5]
        peak_hours = [12, 13, 14, 15, 16]

        avg_pf = (
            float(pd.to_numeric(work["factor_potencia"], errors="coerce").dropna().mean())
            if "factor_potencia" in work.columns
            and pd.to_numeric(work["factor_potencia"], errors="coerce").notna().any()
            else 0.91
        )
        avg_tariff = float(work["tarifa_usd_kwh"].mean())

        night_saved_daily_kwh = 0.0
        night_saved_daily_usd = 0.0
        shift_saved_daily_usd = 0.0
        solar_daily_kwh = 0.0
        solar_daily_usd = 0.0

        hourly_profile: list[HourlySimulationPoint] = []
        for h in range(24):
            base_h = float(hourly_kwh.loc[h])
            cost_h = float(hourly_cost.loc[h])
            effective_tariff_h = cost_h / max(base_h, 1e-6) if base_h > 0 else avg_tariff

            opt_h = base_h
            # 1. Apagado/control nocturno
            if h in night_hours:
                reducible = base_h * 0.38 * (req.night_hvac_reduction_pct / 100.0)
                opt_h = max(0.0, opt_h - reducible)
                night_saved_daily_kwh += reducible
                night_saved_daily_usd += reducible * effective_tariff_h

            # 2. Desplazamiento de carga Pico -> Valle ($0.24 vs $0.11 = $0.13/kWh diferencial)
            if h in peak_hours:
                shifted_kwh = opt_h * 0.5 * (req.peak_load_shift_pct / 100.0)
                opt_h = max(0.0, opt_h - shifted_kwh)
                shift_saved_daily_usd += shifted_kwh * max(effective_tariff_h - 0.11, 0.08)

            # 3. Generación Solar PV (07:00 - 17:00)
            solar_h = 0.0
            if 7 <= h <= 17 and req.solar_pv_capacity_kwp > 0:
                irradiance_factor = math.sin(((h - 6) * math.pi) / 12.0)
                raw_solar = req.solar_pv_capacity_kwp * 0.78 * max(irradiance_factor, 0.0)
                solar_h = min(opt_h, raw_solar)
                opt_h = max(0.0, opt_h - solar_h)
                solar_daily_kwh += solar_h
                solar_daily_usd += solar_h * effective_tariff_h

            hourly_profile.append(
                HourlySimulationPoint(
                    hour_label=f"{h:02d}:00",
                    baseline_kwh=round(base_h, 2),
                    optimized_kwh=round(opt_h, 2),
                    solar_offset_kwh=round(solar_h, 2),
                )
            )

        baseline_monthly_kwh = round(float(hourly_kwh.sum()) * 30.0, 2)
        baseline_monthly_cost = round(float(hourly_cost.sum()) * 30.0, 2)

        night_month_kwh = round(night_saved_daily_kwh * 30.0, 2)
        night_month_usd = round(night_saved_daily_usd * 30.0, 2)

        solar_month_kwh = round(solar_daily_kwh * 30.0, 2)
        solar_month_usd = round(solar_daily_usd * 30.0, 2)

        shift_month_usd = round(shift_saved_daily_usd * 30.0, 2)

        # 4. Corrección de factor de potencia (evita penalizaciones reactivas y pérdidas técnicas)
        pf_gain = max(0.0, req.target_power_factor - avg_pf)
        pf_month_kwh = round(baseline_monthly_kwh * min(0.025, pf_gain * 0.28), 2)
        reactive_penalty_avoided = round(
            baseline_monthly_cost * (0.045 if (avg_pf < 0.93 and req.target_power_factor >= 0.94) else pf_gain * 0.35),
            2,
        )
        pf_month_usd = round(pf_month_kwh * avg_tariff + reactive_penalty_avoided, 2)

        # Ajustar si el total escalado difiere por month_scale (el perfil ya está normalizado a 30 días)
        _ = month_scale

        saved_monthly_kwh = round(min(baseline_monthly_kwh, night_month_kwh + solar_month_kwh + pf_month_kwh), 2)
        projected_monthly_kwh = round(max(0.0, baseline_monthly_kwh - saved_monthly_kwh), 2)
        savings_pct = round((saved_monthly_kwh / max(baseline_monthly_kwh, 1e-6)) * 100.0, 1)

        saved_monthly_usd = round(
            min(baseline_monthly_cost * 0.85, night_month_usd + solar_month_usd + shift_month_usd + pf_month_usd),
            2,
        )
        projected_monthly_cost = round(max(0.0, baseline_monthly_cost - saved_monthly_usd), 2)
        annual_savings_usd = round(saved_monthly_usd * 12.0, 2)

        co2_avoided_monthly_kg = round(saved_monthly_kwh * CO2_KG_PER_KWH, 1)
        equivalent_trees = int(round((co2_avoided_monthly_kg * 12.0) / 21.0))

        payback_months = (
            round(req.capex_investment_usd / saved_monthly_usd, 1)
            if saved_monthly_usd > 0 and req.capex_investment_usd > 0
            else None
        )
        roi_3yr_pct = (
            round(((annual_savings_usd * 3.0 - req.capex_investment_usd) / req.capex_investment_usd) * 100.0, 1)
            if req.capex_investment_usd > 0
            else 0.0
        )

        levers = [
            SimulationLeverImpact(
                lever="Control Nocturno HVAC / Cargas Ociosas",
                saved_kwh_month=night_month_kwh,
                saved_usd_month=night_month_usd,
            ),
            SimulationLeverImpact(
                lever="Autogeneración Solar Fotovoltaica",
                saved_kwh_month=solar_month_kwh,
                saved_usd_month=solar_month_usd,
            ),
            SimulationLeverImpact(
                lever="Desplazamiento Tarifario Pico → Valle",
                saved_kwh_month=0.0,
                saved_usd_month=shift_month_usd,
            ),
            SimulationLeverImpact(
                lever="Corrección de Factor de Potencia (cos φ)",
                saved_kwh_month=pf_month_kwh,
                saved_usd_month=pf_month_usd,
            ),
        ]

        return WhatIfSimulationResponse(
            dataset_id=dataset_id,
            baseline_monthly_kwh=baseline_monthly_kwh,
            projected_monthly_kwh=projected_monthly_kwh,
            saved_monthly_kwh=saved_monthly_kwh,
            savings_pct=savings_pct,
            baseline_monthly_cost_usd=baseline_monthly_cost,
            projected_monthly_cost_usd=projected_monthly_cost,
            saved_monthly_usd=saved_monthly_usd,
            reactive_penalty_avoided_usd=reactive_penalty_avoided,
            annual_savings_usd=annual_savings_usd,
            co2_avoided_monthly_kg=co2_avoided_monthly_kg,
            equivalent_trees_planted=equivalent_trees,
            payback_months=payback_months,
            roi_3yr_pct=roi_3yr_pct,
            hourly_profile=hourly_profile,
            levers=levers,
        )

    def compare_datasets(
        self,
        dataset_a_id: int,
        dataset_b_id: int,
        user_id: int,
    ) -> DatasetComparisonResponse:
        """Compara KPIs, desperdicio fantasma y distribución por circuito entre dos datasets."""
        dash_a = self.analytics.run_analysis(dataset_a_id, user_id, horizon_days=7, persist_result=False)
        dash_b = self.analytics.run_analysis(dataset_b_id, user_id, horizon_days=7, persist_result=False)

        def _pct_delta(val_a: float, val_b: float) -> float:
            if abs(val_a) < 1e-6:
                return 0.0 if abs(val_b) < 1e-6 else 100.0
            return round(((val_b - val_a) / abs(val_a)) * 100.0, 1)

        kwh_delta = _pct_delta(dash_a.kpis.total_kwh, dash_b.kpis.total_kwh)
        cost_delta = _pct_delta(dash_a.kpis.estimated_cost_usd, dash_b.kpis.estimated_cost_usd)
        peak_delta = _pct_delta(dash_a.kpis.peak_demand_kw, dash_b.kpis.peak_demand_kw)
        waste_delta = _pct_delta(dash_a.kpis.phantom_waste_kwh, dash_b.kpis.phantom_waste_kwh)

        map_a = {z.zona_circuito: z.kwh_consumo for z in dash_a.zone_breakdown}
        map_b = {z.zona_circuito: z.kwh_consumo for z in dash_b.zone_breakdown}
        all_zones = sorted(set(map_a.keys()) | set(map_b.keys()))

        zone_rows = [
            ZoneComparisonRow(
                zona_circuito=z,
                dataset_a_kwh=round(map_a.get(z, 0.0), 2),
                dataset_b_kwh=round(map_b.get(z, 0.0), 2),
                delta_pct=_pct_delta(map_a.get(z, 0.0), map_b.get(z, 0.0)),
            )
            for z in all_zones
        ]

        # Ganador de eficiencia según menor proporción de desperdicio y mejor factor de potencia
        waste_ratio_a = dash_a.kpis.phantom_waste_kwh / max(dash_a.kpis.total_kwh, 1.0)
        waste_ratio_b = dash_b.kpis.phantom_waste_kwh / max(dash_b.kpis.total_kwh, 1.0)
        pf_a = dash_a.kpis.avg_power_factor or 0.90
        pf_b = dash_b.kpis.avg_power_factor or 0.90

        score_a = (1.0 - waste_ratio_a) * 60.0 + pf_a * 40.0
        score_b = (1.0 - waste_ratio_b) * 60.0 + pf_b * 40.0
        winner = dash_a.dataset_name if score_a >= score_b else dash_b.dataset_name

        verdict = (
            f"{winner} exhibe mejor eficiencia operativa relativa "
            f"(diferencia de consumo global: {kwh_delta:+.1f}%, costo: {cost_delta:+.1f}%, "
            f"desperdicio fantasma: {waste_delta:+.1f}%)."
        )

        return DatasetComparisonResponse(
            dataset_a_id=dash_a.dataset_id,
            dataset_a_name=dash_a.dataset_name,
            dataset_b_id=dash_b.dataset_id,
            dataset_b_name=dash_b.dataset_name,
            kpis_a=dash_a.kpis,
            kpis_b=dash_b.kpis,
            kwh_delta_pct=kwh_delta,
            cost_delta_pct=cost_delta,
            peak_kw_delta_pct=peak_delta,
            phantom_waste_delta_pct=waste_delta,
            efficiency_winner=winner,
            executive_verdict=verdict,
            zone_comparison=zone_rows,
        )
