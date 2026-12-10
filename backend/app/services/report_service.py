"""Servicio de generación, historial y exportación de informes en PDF, Excel (.xlsx), CSV y JSON."""

import csv
import json
from pathlib import Path
from typing import Any

from fastapi import HTTPException, status
import openpyxl
from openpyxl.styles import Font, PatternFill
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import BASE_DIR
from app.models.analysis import AnalysisResult, Report
from app.models.dataset import Dataset
from app.schemas.report_schemas import ReportCreateRequest, ReportItemResponse, ReportListResponse
from app.services.ai_service import AiService
from app.services.analytics_service import AnalyticsService


MEDIA_TYPES = {
    "pdf": "application/pdf",
    "xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    "csv": "text/csv; charset=utf-8",
    "json": "application/json",
}


class ReportService:
    """Compila informes ejecutivos desde resultados analíticos e IA y los exporta a disco."""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.analytics = AnalyticsService(db)
        self.ai = AiService(db)
        self.reports_dir = BASE_DIR / "data" / "reports"
        self.reports_dir.mkdir(parents=True, exist_ok=True)

    @staticmethod
    def _pdf_safe(text: str) -> str:
        """Reemplaza caracteres fuera de Latin-1 para evitar cuadros negros en Helvetica PDF."""
        replacements = {
            "→": "->",
            "✦": "*",
            "μ": "media ",
            "≥": ">=",
            "≤": "<=",
            "₂": "2",
            "—": "-",
            "–": "-",
            "•": "*",
        }
        out = str(text)
        for src, dst in replacements.items():
            out = out.replace(src, dst)
        return out.encode("latin-1", errors="replace").decode("latin-1")

    def _write_pdf_report(
        self,
        dest: Path,
        title: str,
        dataset: Dataset,
        analysis: AnalysisResult,
        insights: dict[str, Any],
        sections: set[str],
    ) -> None:
        doc = SimpleDocTemplate(str(dest), pagesize=letter, leftMargin=42, rightMargin=42, topMargin=42, bottomMargin=42)
        styles = getSampleStyleSheet()
        title_style = ParagraphStyle(
            "DVTitle",
            parent=styles["Heading1"],
            fontName="Helvetica-Bold",
            fontSize=18,
            textColor=colors.HexColor("#065F46"),
            spaceAfter=6,
        )
        h2_style = ParagraphStyle(
            "DVH2",
            parent=styles["Heading2"],
            fontName="Helvetica-Bold",
            fontSize=12,
            textColor=colors.HexColor("#0F172A"),
            spaceBefore=12,
            spaceAfter=6,
        )
        body_style = ParagraphStyle(
            "DVBody",
            parent=styles["BodyText"],
            fontName="Helvetica",
            fontSize=9.5,
            leading=13,
            textColor=colors.HexColor("#1E293B"),
        )

        elements: list[Any] = [
            Paragraph(self._pdf_safe(title), title_style),
            Paragraph(
                self._pdf_safe(
                    f"DataVision Energy | Dataset: {dataset.name} ({dataset.row_count} registros, "
                    f"{dataset.completeness_pct:.1f}% completitud)"
                ),
                body_style,
            ),
            Spacer(1, 12),
        ]

        kpis = analysis.kpis or {}
        if "kpis" in sections:
            elements.append(Paragraph("1. Indicadores Clave de Consumo Energetico", h2_style))
            kpi_rows = [
                ["Indicador", "Valor", "Indicador", "Valor"],
                [
                    "Consumo Total",
                    f"{kpis.get('total_kwh', 0):,.2f} kWh",
                    "Pico de Demanda",
                    f"{kpis.get('peak_demand_kw', 0):,.2f} kW",
                ],
                [
                    "Costo Estimado",
                    f"${kpis.get('estimated_cost_usd', 0):,.2f} USD",
                    "Anomalias Activas",
                    f"{kpis.get('active_anomalies_count', 0)} ({kpis.get('critical_anomalies_count', 0)} criticas)",
                ],
                [
                    "Consumo Fantasma",
                    f"{kpis.get('phantom_waste_kwh', 0):,.2f} kWh",
                    "Huella CO2e",
                    f"{kpis.get('estimated_co2_kg', 0):,.1f} kg CO2e",
                ],
            ]
            t = Table(kpi_rows, colWidths=[125, 135, 125, 135])
            t.setStyle(
                TableStyle(
                    [
                        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0F172A")),
                        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                        ("FONTNAME", (0, 1), (-1, -1), "Helvetica"),
                        ("FONTSIZE", (0, 0), (-1, -1), 9),
                        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
                        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.HexColor("#F8FAFC"), colors.white]),
                        ("PADDING", (0, 0), (-1, -1), 6),
                    ]
                )
            )
            elements.extend([t, Spacer(1, 10)])

        zones = (analysis.series_data or {}).get("zone_breakdown", [])
        if "zones" in sections and zones:
            elements.append(Paragraph("2. Comparativa por Zona / Circuito", h2_style))
            z_rows = [["Zona / Circuito", "Consumo (kWh)", "Participacion", "Costo (USD)", "Estado"]]
            for z in zones[:8]:
                z_rows.append(
                    [
                        self._pdf_safe(z["zona_circuito"]),
                        f"{z['kwh_consumo']:,.2f}",
                        f"{z['share_pct']:.1f}%",
                        f"${z['costo_usd']:,.2f}",
                        self._pdf_safe(z["efficiency_tag"]),
                    ]
                )
            zt = Table(z_rows, colWidths=[130, 85, 75, 80, 150])
            zt.setStyle(
                TableStyle(
                    [
                        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#065F46")),
                        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                        ("FONTSIZE", (0, 0), (-1, -1), 8.5),
                        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
                        ("PADDING", (0, 0), (-1, -1), 5),
                    ]
                )
            )
            elements.extend([zt, Spacer(1, 10)])

        anomalies = analysis.anomalies or []
        if "anomalies" in sections and anomalies:
            elements.append(Paragraph("3. Anomalias Detectadas (Isolation Forest)", h2_style))
            a_rows = [["Marca Temporal", "Zona", "Categoria", "Severidad", "Desperdicio Est."]]
            for a in anomalies[:8]:
                a_rows.append(
                    [
                        self._pdf_safe(a["timestamp"]),
                        self._pdf_safe(a["zona_circuito"]),
                        self._pdf_safe(a["category"]),
                        self._pdf_safe(a["severity"]),
                        f"${a['estimated_waste_usd']:,.2f}",
                    ]
                )
            at = Table(a_rows, colWidths=[115, 95, 145, 70, 95])
            at.setStyle(
                TableStyle(
                    [
                        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#7F1D1D")),
                        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                        ("FONTSIZE", (0, 0), (-1, -1), 8),
                        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
                        ("PADDING", (0, 0), (-1, -1), 5),
                    ]
                )
            )
            elements.extend([at, Spacer(1, 10)])

        forecast = analysis.forecast or {}
        if "forecast" in sections:
            elements.append(Paragraph("4. Pronostico Predictivo (Scikit-learn)", h2_style))
            m = analysis.model_metrics or {}
            elements.append(
                Paragraph(
                    self._pdf_safe(
                        f"Modelo: {m.get('forecast_model', 'GradientBoostingRegressor')} | "
                        f"R2: {m.get('r2')} | MAE: {m.get('mae_kwh')} kWh | "
                        f"Total proyectado ({forecast.get('horizon_days', 7)} dias): "
                        f"{forecast.get('predicted_total_kwh', 0):,.1f} kWh. {forecast.get('peak_alert_message', '')}"
                    ),
                    body_style,
                )
            )

        if "ai_recommendations" in sections:
            elements.append(Paragraph("5. Resumen Ejecutivo y Recomendaciones IA", h2_style))
            for line in str(insights.get("executive_summary", "")).splitlines():
                if line.strip():
                    elements.append(Paragraph(self._pdf_safe(line), body_style))
            elements.append(Spacer(1, 6))
            for rec in insights.get("recommendations", []):
                elements.append(
                    Paragraph(
                        self._pdf_safe(
                            f"* [{rec['priority']}] {rec['title']} (+${rec['estimated_savings_usd_month']:.2f} USD/mes): "
                            f"{rec['description']}"
                        ),
                        body_style,
                    )
                )

        doc.build(elements)

    @staticmethod
    def _write_xlsx_report(
        dest: Path,
        title: str,
        dataset: Dataset,
        analysis: AnalysisResult,
        insights: dict[str, Any],
    ) -> None:
        wb = openpyxl.Workbook()
        hdr_fill = PatternFill(start_color="065F46", end_color="065F46", fill_type="solid")
        hdr_font = Font(color="FFFFFF", bold=True)

        # Hoja 1: KPIs
        ws_kpi = wb.active
        ws_kpi.title = "KPIs"
        ws_kpi.append(["Informe", title])
        ws_kpi.append(["Dataset", dataset.name])
        ws_kpi.append([])
        ws_kpi.append(["Indicador", "Valor"])
        for cell in ws_kpi[4]:
            cell.fill = hdr_fill
            cell.font = hdr_font
        for k, v in (analysis.kpis or {}).items():
            ws_kpi.append([k, v])

        # Hoja 2: Zonas
        ws_z = wb.create_sheet("Zonas")
        ws_z.append(["Zona", "Consumo kWh", "Participacion %", "Costo USD", "Factor Potencia", "Estado"])
        for cell in ws_z[1]:
            cell.fill = hdr_fill
            cell.font = hdr_font
        for z in (analysis.series_data or {}).get("zone_breakdown", []):
            ws_z.append([z["zona_circuito"], z["kwh_consumo"], z["share_pct"], z["costo_usd"], z.get("avg_power_factor"), z["efficiency_tag"]])

        # Hoja 3: Anomalias
        ws_a = wb.create_sheet("Anomalias")
        ws_a.append(["Timestamp", "Zona", "kWh", "Severidad", "Categoria", "Desperdicio USD", "Descripcion"])
        for cell in ws_a[1]:
            cell.fill = hdr_fill
            cell.font = hdr_font
        for a in (analysis.anomalies or []):
            ws_a.append([a["timestamp"], a["zona_circuito"], a["kwh_consumo"], a["severity"], a["category"], a["estimated_waste_usd"], a["description"]])

        # Hoja 4: Pronostico diario
        ws_f = wb.create_sheet("Pronostico")
        ws_f.append(["Fecha", "Prediccion kWh", "Limite Inferior", "Limite Superior", "Alerta Pico"])
        for cell in ws_f[1]:
            cell.fill = hdr_fill
            cell.font = hdr_font
        for p in (analysis.forecast or {}).get("daily_points", []):
            ws_f.append([p["timestamp"], p["predicted_kwh"], p["lower_kwh"], p["upper_kwh"], p["is_peak_warning"]])

        # Hoja 5: Recomendaciones IA
        ws_r = wb.create_sheet("Recomendaciones_IA")
        ws_r.append(["Prioridad", "Titulo", "Categoria", "Ahorro kWh/mes", "Ahorro USD/mes", "CO2 kg/mes", "Descripcion"])
        for cell in ws_r[1]:
            cell.fill = hdr_fill
            cell.font = hdr_font
        for r in insights.get("recommendations", []):
            ws_r.append([
                r["priority"],
                r["title"],
                r["category"],
                r["estimated_savings_kwh_month"],
                r["estimated_savings_usd_month"],
                r["estimated_co2_reduction_kg"],
                r["description"],
            ])

        wb.save(dest)

    @staticmethod
    def _write_csv_report(dest: Path, dataset: Dataset, analysis: AnalysisResult, insights: dict[str, Any]) -> None:
        with dest.open("w", newline="", encoding="utf-8-sig") as f:
            writer = csv.writer(f)
            writer.writerow(["SECCION", "CAMPO_O_ZONA", "VALOR_1", "VALOR_2", "DETALLE"])
            for k, v in (analysis.kpis or {}).items():
                writer.writerow(["KPI", k, v, "", dataset.name])
            for z in (analysis.series_data or {}).get("zone_breakdown", []):
                writer.writerow(["ZONA", z["zona_circuito"], z["kwh_consumo"], z["costo_usd"], z["efficiency_tag"]])
            for a in (analysis.anomalies or []):
                writer.writerow(["ANOMALIA", a["timestamp"], a["kwh_consumo"], a["estimated_waste_usd"], a["description"]])
            for p in (analysis.forecast or {}).get("daily_points", []):
                writer.writerow(["PRONOSTICO", p["timestamp"], p["predicted_kwh"], p["upper_kwh"], f"peak={p['is_peak_warning']}"])
            for r in insights.get("recommendations", []):
                writer.writerow(["RECOMENDACION_IA", r["title"], r["estimated_savings_kwh_month"], r["estimated_savings_usd_month"], r["description"]])

    def generate_report(
        self,
        dataset_id: int,
        user_id: int,
        req: ReportCreateRequest,
    ) -> ReportItemResponse:
        """Compila el informe en el formato solicitado y lo registra en la tabla reports."""
        dataset, analysis = self.analytics.get_latest_or_run(dataset_id, user_id)
        insights_obj = self.ai.get_insights(dataset.id, user_id)
        insights = insights_obj.model_dump()

        title = (req.title or f"Informe Ejecutivo Energético — {dataset.name}").strip()[:220]
        sections = req.sections_included or ["kpis", "zones", "anomalies", "forecast", "ai_recommendations"]

        report = Report(
            user_id=user_id,
            dataset_id=dataset.id,
            title=title,
            export_format=req.export_format,
            sections_included=sections,
            status="completed",
        )
        self.db.add(report)
        self.db.commit()
        self.db.refresh(report)

        dest = self.reports_dir / f"report_{report.id}.{req.export_format}"
        if req.export_format == "pdf":
            self._write_pdf_report(dest, title, dataset, analysis, insights, set(sections))
        elif req.export_format == "xlsx":
            self._write_xlsx_report(dest, title, dataset, analysis, insights)
        elif req.export_format == "csv":
            self._write_csv_report(dest, dataset, analysis, insights)
        else:
            payload = {
                "report_id": report.id,
                "report_code": f"REP-{report.id:03d}",
                "title": title,
                "dataset": {"id": dataset.id, "name": dataset.name, "rows": dataset.row_count},
                "kpis": analysis.kpis,
                "series_data": analysis.series_data,
                "anomalies": analysis.anomalies,
                "forecast": analysis.forecast,
                "model_metrics": analysis.model_metrics,
                "ai_insights": insights,
            }
            dest.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

        report.file_path = str(dest)
        self.db.add(report)
        self.db.commit()
        self.db.refresh(report)

        return ReportItemResponse(
            id=report.id,
            report_code=f"REP-{report.id:03d}",
            dataset_id=dataset.id,
            dataset_name=dataset.name,
            title=report.title,
            model_summary="IsolationForest + GBoost + IA",
            export_format=report.export_format,
            sections_included=list(report.sections_included or []),
            status=report.status,
            created_at=report.created_at,
        )

    def list_user_reports(self, user_id: int, dataset_id: int | None = None) -> ReportListResponse:
        """Lista historial de informes del usuario junto a métricas agregadas para la pantalla 07."""
        stmt = select(Report).where(Report.user_id == user_id)
        if dataset_id is not None:
            stmt = stmt.where(Report.dataset_id == dataset_id)
        reports = list(self.db.scalars(stmt.order_by(Report.created_at.desc(), Report.id.desc())))

        ds_ids = {r.dataset_id for r in reports}
        ds_names: dict[int, str] = {}
        latest_savings_by_ds: dict[int, float] = {}
        for d_id in ds_ids:
            ds = self.db.get(Dataset, d_id)
            if ds:
                ds_names[d_id] = ds.name
            latest_an = self.db.scalar(
                select(AnalysisResult)
                .where(AnalysisResult.dataset_id == d_id)
                .order_by(AnalysisResult.created_at.desc(), AnalysisResult.id.desc())
            )
            if latest_an and latest_an.kpis:
                latest_savings_by_ds[d_id] = float(latest_an.kpis.get("potential_savings_usd", 0.0) or 0.0)

        items = [
            ReportItemResponse(
                id=r.id,
                report_code=f"REP-{r.id:03d}",
                dataset_id=r.dataset_id,
                dataset_name=ds_names.get(r.dataset_id, f"Dataset #{r.dataset_id}"),
                title=r.title,
                model_summary="IsolationForest + GBoost + IA",
                export_format=r.export_format,
                sections_included=list(r.sections_included or []),
                status=r.status,
                created_at=r.created_at,
            )
            for r in reports
        ]

        documented_savings = round(sum(latest_savings_by_ds.values()), 2)
        last_fmt = reports[0].export_format.upper() if reports else None
        last_at = reports[0].created_at if reports else None

        return ReportListResponse(
            total_reports=len(items),
            documented_savings_usd=documented_savings,
            last_export_format=last_fmt,
            last_export_at=last_at,
            items=items,
        )

    def get_report_detail(self, report_id: int, user_id: int) -> ReportItemResponse:
        """Retorna metadatos de un informe verificando propiedad del usuario."""
        report = self.db.scalar(
            select(Report).where(Report.id == report_id, Report.user_id == user_id)
        )
        if not report:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Informe no encontrado.")
        ds = self.db.get(Dataset, report.dataset_id)
        return ReportItemResponse(
            id=report.id,
            report_code=f"REP-{report.id:03d}",
            dataset_id=report.dataset_id,
            dataset_name=ds.name if ds else f"Dataset #{report.dataset_id}",
            title=report.title,
            model_summary="IsolationForest + GBoost + IA",
            export_format=report.export_format,
            sections_included=list(report.sections_included or []),
            status=report.status,
            created_at=report.created_at,
        )

    def get_report_for_download(self, report_id: int, user_id: int) -> tuple[Report, Path, str]:
        """Valida propiedad y existencia del archivo físico para descarga directa."""
        report = self.db.scalar(
            select(Report).where(Report.id == report_id, Report.user_id == user_id)
        )
        if not report or not report.file_path:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Informe no encontrado.")
        path = Path(report.file_path)
        if not path.exists():
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Archivo de informe no encontrado en disco.")
        media_type = MEDIA_TYPES.get(report.export_format, "application/octet-stream")
        return report, path, media_type
