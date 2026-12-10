import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  AlertTriangle,
  Bot,
  DollarSign,
  FileText,
  Gauge,
  Moon,
  RefreshCw,
  Zap,
} from "lucide-react";
import { KpiCard } from "../components/cards/KpiCard";
import { LoadForecastChart } from "../components/charts/LoadForecastChart";
import { ZoneDonutChart } from "../components/charts/ZoneDonutChart";
import { Badge } from "../components/common/Badge";
import { Button } from "../components/common/Button";
import { EmptyDatasetState } from "../components/common/EmptyDatasetState";
import { Spinner } from "../components/common/Spinner";
import { DataTable, type TableColumn } from "../components/tables/DataTable";
import { useAppContext } from "../hooks/useAppContext";
import type { AnalyticsDashboardResponse, ZoneBreakdownItem } from "../interfaces";
import { DashboardLayout } from "../layouts/DashboardLayout";
import { analyticsService } from "../services/analyticsService";

export function DashboardPage() {
  const { activeDatasetId, activeDataset, isDatasetsLoading } = useAppContext();
  const [dashboard, setDashboard] = useState<AnalyticsDashboardResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [recomputing, setRecomputing] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  useEffect(() => {
    let mounted = true;

    async function loadDashboard() {
      if (!activeDatasetId) {
        setDashboard(null);
        return;
      }
      setLoading(true);
      setErrorMsg(null);
      try {
        const data = await analyticsService.getDashboard(activeDatasetId, { horizon_days: 7 });
        if (mounted) setDashboard(data);
      } catch (err) {
        if (mounted) {
          setErrorMsg(err instanceof Error ? err.message : "No se pudo cargar el dashboard.");
        }
      } finally {
        if (mounted) setLoading(false);
      }
    }

    void loadDashboard();
    return () => {
      mounted = false;
    };
  }, [activeDatasetId]);

  async function handleRecompute() {
    if (!activeDatasetId) return;
    setRecomputing(true);
    setErrorMsg(null);
    try {
      const updated = await analyticsService.runAnalysis(activeDatasetId, 7);
      setDashboard(updated);
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Error recalculando analítica.");
    } finally {
      setRecomputing(false);
    }
  }

  const zoneColumns: TableColumn<ZoneBreakdownItem>[] = [
    {
      key: "zona",
      header: "Zona / Circuito",
      render: (z) => <span className="font-medium text-slate-100">{z.zona_circuito}</span>,
    },
    {
      key: "kwh",
      header: "Consumo (kWh)",
      align: "right",
      render: (z) => <span className="font-mono">{z.kwh_consumo.toLocaleString("es-CO")}</span>,
    },
    {
      key: "share",
      header: "Participación",
      align: "right",
      render: (z) => <span className="font-mono text-cyan-300">{z.share_pct.toFixed(1)}%</span>,
    },
    {
      key: "cost",
      header: "Costo (USD)",
      align: "right",
      render: (z) => <span className="font-mono">\${z.costo_usd.toFixed(2)}</span>,
    },
    {
      key: "tag",
      header: "Estado",
      render: (z) => (
        <Badge
          variant={
            z.efficiency_tag.includes("Alto") || z.efficiency_tag.includes("Revisar")
              ? "amber"
              : "emerald"
          }
        >
          {z.efficiency_tag}
        </Badge>
      ),
    },
  ];

  return (
    <DashboardLayout
      title="Dashboard Principal"
      subtitle="Resumen energético global, desperdicio fantasma y proyecciones Scikit-learn"
    >
      {isDatasetsLoading || loading ? (
        <Spinner fullHeight label="Calculando KPIs y modelos energéticos..." />
      ) : !activeDataset ? (
        <EmptyDatasetState />
      ) : errorMsg ? (
        <div className="dv-panel border-danger/40 p-6 text-sm text-red-300">{errorMsg}</div>
      ) : dashboard ? (
        <>
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div className="flex flex-wrap items-center gap-2 text-xs text-slate-400">
              <span>Versión analizada:</span>
              <Badge variant={dashboard.version_analyzed === "processed" ? "emerald" : "amber"}>
                {dashboard.version_analyzed === "processed" ? "Limpio / Procesado" : "Crudo (Raw)"}
              </Badge>
              <span>· Modelo: {dashboard.model_metrics.forecast_model}</span>
            </div>

            <div className="flex flex-wrap items-center gap-2">
              <Button
                variant="secondary"
                size="sm"
                isLoading={recomputing}
                icon={<RefreshCw className="h-3.5 w-3.5" />}
                onClick={() => void handleRecompute()}
              >
                Actualizar modelos ML
              </Button>
              <Link to="/ai">
                <Button variant="ai" size="sm" icon={<Bot className="h-3.5 w-3.5" />}>
                  Consultar DataVision AI
                </Button>
              </Link>
              <Link to="/reports">
                <Button variant="primary" size="sm" icon={<FileText className="h-3.5 w-3.5" />}>
                  Exportar informe
                </Button>
              </Link>
            </div>
          </div>

          <section className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
            <KpiCard
              title="Consumo Total"
              value={`${dashboard.kpis.total_kwh.toLocaleString("es-CO")} kWh`}
              subtitle={`Promedio diario: ${dashboard.kpis.avg_daily_kwh.toFixed(1)} kWh`}
              delta={`${dashboard.kpis.period_delta_pct >= 0 ? "+" : ""}${dashboard.kpis.period_delta_pct.toFixed(1)}% tendencia`}
              deltaTone={dashboard.kpis.period_delta_pct <= 0 ? "positive" : "negative"}
              accent="emerald"
              icon={<Zap className="h-5 w-5" />}
            />
            <KpiCard
              title="Costo Eléctrico Estimado"
              value={`$${dashboard.kpis.estimated_cost_usd.toLocaleString("es-CO", {
                minimumFractionDigits: 2,
                maximumFractionDigits: 2,
              })}`}
              subtitle={`Tarifa media: $${dashboard.kpis.avg_tariff_usd_kwh.toFixed(3)}/kWh`}
              delta={`CO₂: ${dashboard.kpis.estimated_co2_kg.toFixed(0)} kg`}
              accent="cyan"
              icon={<DollarSign className="h-5 w-5" />}
            />
            <KpiCard
              title="Demanda Pico"
              value={`${dashboard.kpis.peak_demand_kw.toFixed(1)} kW`}
              subtitle={`Zona: ${dashboard.kpis.peak_zone ?? "General"}`}
              delta={
                dashboard.kpis.avg_power_factor !== null
                  ? `FP medio: ${dashboard.kpis.avg_power_factor.toFixed(2)}`
                  : undefined
              }
              accent="amber"
              icon={<Gauge className="h-5 w-5" />}
            />
            <KpiCard
              title="Desperdicio Fantasma Nocturno"
              value={`${dashboard.kpis.phantom_waste_kwh.toFixed(1)} kWh`}
              subtitle={`Ahorro potencial: $${dashboard.kpis.potential_savings_usd.toFixed(2)}`}
              delta={`${dashboard.kpis.active_anomalies_count} anomalías (${dashboard.kpis.critical_anomalies_count} críticas)`}
              deltaTone={dashboard.kpis.critical_anomalies_count > 0 ? "negative" : "positive"}
              accent="danger"
              icon={<Moon className="h-5 w-5" />}
            />
          </section>

          <section className="grid gap-6 lg:grid-cols-3">
            <div className="dv-panel p-5 lg:col-span-2">
              <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
                <div>
                  <h2 className="text-base font-semibold text-slate-100">
                    Consumo Real vs Pronóstico ML (7 días)
                  </h2>
                  <p className="text-xs text-slate-400">
                    {dashboard.forecast.peak_alert_message}
                  </p>
                </div>
                {dashboard.model_metrics.r2 !== null && (
                  <Badge variant="cyan">R² {dashboard.model_metrics.r2.toFixed(2)}</Badge>
                )}
              </div>
              <LoadForecastChart
                trendSeries={dashboard.trend_series}
                forecastPoints={dashboard.forecast.daily_points}
                showForecast
              />
            </div>

            <div className="dv-panel p-5">
              <h2 className="mb-1 text-base font-semibold text-slate-100">
                Distribución por Circuito
              </h2>
              <p className="mb-4 text-xs text-slate-400">
                Participación porcentual sobre {dashboard.kpis.total_kwh.toFixed(0)} kWh
              </p>
              <ZoneDonutChart zones={dashboard.zone_breakdown} />
            </div>
          </section>

          <section className="grid gap-6 lg:grid-cols-3">
            <div className="dv-panel p-5 lg:col-span-2">
              <div className="mb-4 flex items-center justify-between">
                <h2 className="text-base font-semibold text-slate-100">
                  Desempeño por Zona / Circuito
                </h2>
                <Link
                  to="/analytics"
                  className="text-xs font-medium text-cyan-400 hover:underline"
                >
                  Ver análisis completo →
                </Link>
              </div>
              <DataTable
                columns={zoneColumns}
                rows={dashboard.zone_breakdown}
                rowKey={(row) => row.zona_circuito}
              />
            </div>

            <div className="dv-panel p-5">
              <div className="mb-4 flex items-center justify-between">
                <h2 className="flex items-center gap-2 text-base font-semibold text-slate-100">
                  <AlertTriangle className="h-4 w-4 text-amber-400" />
                  Anomalías Recientes
                </h2>
                <Badge variant="danger">{dashboard.anomalies.length}</Badge>
              </div>

              {dashboard.anomalies.length === 0 ? (
                <p className="text-xs text-slate-400">
                  No se detectaron comportamientos anómalos en este dataset.
                </p>
              ) : (
                <div className="space-y-3">
                  {dashboard.anomalies.slice(0, 4).map((item, idx) => (
                    <div
                      key={`${item.timestamp}-${idx}`}
                      className="rounded-lg border border-subtle bg-surface/80 p-3 text-xs"
                    >
                      <div className="flex items-center justify-between gap-2">
                        <span className="font-semibold text-slate-100">{item.zona_circuito}</span>
                        <Badge variant={item.severity === "crítica" ? "danger" : "amber"}>
                          {item.severity}
                        </Badge>
                      </div>
                      <p className="mt-1 text-slate-400">{item.description}</p>
                      <div className="mt-2 flex items-center justify-between font-mono text-[11px] text-slate-300">
                        <span>{item.timestamp.slice(0, 16).replace("T", " ")}</span>
                        <span className="text-red-300">
                          +{item.excess_kwh.toFixed(1)} kWh (\${item.estimated_waste_usd.toFixed(2)})
                        </span>
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </section>
        </>
      ) : null}
    </DashboardLayout>
  );
}
