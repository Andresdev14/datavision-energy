import { useEffect, useMemo, useState, type FormEvent } from "react";
import {
  AlertTriangle,
  Cpu,
  Download,
  Filter,
  Layers,
  RefreshCw,
  Search,
  Thermometer,
} from "lucide-react";
import { LoadForecastChart } from "../components/charts/LoadForecastChart";
import { WasteHeatmap } from "../components/charts/WasteHeatmap";
import { ZoneBarChart } from "../components/charts/ZoneBarChart";
import { Badge } from "../components/common/Badge";
import { Button } from "../components/common/Button";
import { EmptyDatasetState } from "../components/common/EmptyDatasetState";
import { Spinner } from "../components/common/Spinner";
import { DataTable, type TableColumn } from "../components/tables/DataTable";
import { useAppContext } from "../hooks/useAppContext";
import type {
  AnalyticsDashboardResponse,
  AnalyticsFilterParams,
  AnomalyItem,
} from "../interfaces";
import { DashboardLayout } from "../layouts/DashboardLayout";
import { analyticsService } from "../services/analyticsService";

export function AnalyticsPage() {
  const { activeDatasetId, activeDataset } = useAppContext();

  const [data, setData] = useState<AnalyticsDashboardResponse | null>(null);
  const [horizonDays, setHorizonDays] = useState<7 | 14 | 30>(7);
  const [zonaFilter, setZonaFilter] = useState("");
  const [franjaFilter, setFranjaFilter] = useState("");
  const [startDate, setStartDate] = useState("");
  const [endDate, setEndDate] = useState("");
  const [chartMode, setChartMode] = useState<"zones" | "tariffs">("zones");
  const [anomalyQuery, setAnomalyQuery] = useState("");
  const [severityFilter, setSeverityFilter] = useState<"all" | "crítica" | "advertencia">("all");
  const [loading, setLoading] = useState(false);
  const [retraining, setRetraining] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  async function fetchAnalytics(params: AnalyticsFilterParams) {
    if (!activeDatasetId) return;
    setLoading(true);
    setErrorMsg(null);
    try {
      const res = await analyticsService.getDashboard(activeDatasetId, params);
      setData(res);
    } catch (err) {
      setErrorMsg(
        err instanceof Error ? err.message : "No se pudieron cargar los resultados analíticos."
      );
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    if (!activeDatasetId) {
      setData(null);
      return;
    }
    void fetchAnalytics({ horizon_days: horizonDays });
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [activeDatasetId, horizonDays]);

  async function handleApplyFilters(e: FormEvent) {
    e.preventDefault();
    await fetchAnalytics({
      horizon_days: horizonDays,
      zona_circuito: zonaFilter || undefined,
      franja_tarifaria: franjaFilter || undefined,
      start_date: startDate || undefined,
      end_date: endDate || undefined,
    });
  }

  async function handleClearFilters() {
    setZonaFilter("");
    setFranjaFilter("");
    setStartDate("");
    setEndDate("");
    await fetchAnalytics({ horizon_days: horizonDays });
  }

  async function handleRetrain() {
    if (!activeDatasetId) return;
    setRetraining(true);
    setErrorMsg(null);
    try {
      const res = await analyticsService.runAnalysis(activeDatasetId, horizonDays);
      setData(res);
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Error re-entrenando modelos ML.");
    } finally {
      setRetraining(false);
    }
  }

  const filteredAnomalies = useMemo(() => {
    const items = data?.anomalies ?? [];
    const q = anomalyQuery.trim().toLowerCase();
    return items.filter((item) => {
      if (severityFilter !== "all" && item.severity !== severityFilter) return false;
      if (!q) return true;
      return (
        item.zona_circuito.toLowerCase().includes(q) ||
        item.category.toLowerCase().includes(q) ||
        item.description.toLowerCase().includes(q)
      );
    });
  }, [data?.anomalies, anomalyQuery, severityFilter]);

  function handleExportAnomaliesCsv() {
    if (filteredAnomalies.length === 0) return;
    const header = "timestamp,zona_circuito,categoria,severidad,kwh_consumo,exceso_kwh,desperdicio_usd,descripcion";
    const rows = filteredAnomalies.map((a) =>
      [
        a.timestamp,
        `"${a.zona_circuito.replace(/"/g, '""')}"`,
        `"${a.category.replace(/"/g, '""')}"`,
        a.severity,
        a.kwh_consumo.toFixed(2),
        a.excess_kwh.toFixed(2),
        a.estimated_waste_usd.toFixed(2),
        `"${a.description.replace(/"/g, '""')}"`,
      ].join(",")
    );
    const csvBlob = new Blob([[header, ...rows].join("\n")], { type: "text/csv;charset=utf-8;" });
    const url = URL.createObjectURL(csvBlob);
    const link = document.createElement("a");
    link.href = url;
    link.download = `anomalias_${activeDataset?.name ?? "datavision"}.csv`;
    document.body.appendChild(link);
    link.click();
    link.remove();
    URL.revokeObjectURL(url);
  }

  const anomalyColumns: TableColumn<AnomalyItem>[] = [
    {
      key: "ts",
      header: "Fecha / Hora",
      render: (a) => (
        <span className="font-mono text-xs">{a.timestamp.slice(0, 16).replace("T", " ")}</span>
      ),
    },
    {
      key: "zone",
      header: "Zona",
      render: (a) => <span className="font-medium text-slate-100">{a.zona_circuito}</span>,
    },
    {
      key: "cat",
      header: "Categoría",
      render: (a) => <span className="text-xs text-slate-300">{a.category}</span>,
    },
    {
      key: "sev",
      header: "Severidad",
      render: (a) => (
        <Badge variant={a.severity === "crítica" ? "danger" : "amber"}>{a.severity}</Badge>
      ),
    },
    {
      key: "excess",
      header: "Exceso",
      align: "right",
      render: (a) => <span className="font-mono text-red-300">+{a.excess_kwh.toFixed(1)} kWh</span>,
    },
    {
      key: "waste",
      header: "Desperdicio USD",
      align: "right",
      render: (a) => <span className="font-mono">{`$${a.estimated_waste_usd.toFixed(2)}`}</span>,
    },
  ];

  return (
    <DashboardLayout
      title="Análisis Visual y Modelos Predictivos"
      subtitle="Filtros dinámicos, Isolation Forest, mapa de calor horario y pronóstico Gradient Boosting"
    >
      {!activeDataset ? (
        <EmptyDatasetState />
      ) : (
        <>
          <form onSubmit={(e) => void handleApplyFilters(e)} className="dv-panel p-4">
            <div className="grid gap-3 md:grid-cols-2 xl:grid-cols-6">
              <div>
                <label htmlFor="horizon-select" className="mb-1 block text-xs text-slate-400">
                  Horizonte pronóstico
                </label>
                <select
                  id="horizon-select"
                  value={horizonDays}
                  onChange={(e) => setHorizonDays(Number(e.target.value) as 7 | 14 | 30)}
                  className="dv-input py-2 text-xs"
                >
                  <option value={7}>7 días</option>
                  <option value={14}>14 días</option>
                  <option value={30}>30 días</option>
                </select>
              </div>

              <div>
                <label htmlFor="zone-select" className="mb-1 block text-xs text-slate-400">
                  Zona / Circuito
                </label>
                <select
                  id="zone-select"
                  value={zonaFilter}
                  onChange={(e) => setZonaFilter(e.target.value)}
                  className="dv-input py-2 text-xs"
                >
                  <option value="">Todas las zonas</option>
                  {(data?.zone_breakdown ?? []).map((z) => (
                    <option key={z.zona_circuito} value={z.zona_circuito}>
                      {z.zona_circuito}
                    </option>
                  ))}
                </select>
              </div>

              <div>
                <label htmlFor="tariff-select" className="mb-1 block text-xs text-slate-400">
                  Franja tarifaria
                </label>
                <select
                  id="tariff-select"
                  value={franjaFilter}
                  onChange={(e) => setFranjaFilter(e.target.value)}
                  className="dv-input py-2 text-xs"
                >
                  <option value="">Todas las franjas</option>
                  <option value="Valle">Valle</option>
                  <option value="Estándar">Estándar</option>
                  <option value="Pico">Pico</option>
                </select>
              </div>

              <div>
                <label htmlFor="start-date" className="mb-1 block text-xs text-slate-400">
                  Desde
                </label>
                <input
                  id="start-date"
                  type="date"
                  value={startDate}
                  onChange={(e) => setStartDate(e.target.value)}
                  className="dv-input py-2 text-xs"
                />
              </div>

              <div>
                <label htmlFor="end-date" className="mb-1 block text-xs text-slate-400">
                  Hasta
                </label>
                <input
                  id="end-date"
                  type="date"
                  value={endDate}
                  onChange={(e) => setEndDate(e.target.value)}
                  className="dv-input py-2 text-xs"
                />
              </div>

              <div className="flex items-end gap-2">
                <Button type="submit" variant="primary" size="sm" icon={<Filter className="h-3.5 w-3.5" />}>
                  Filtrar
                </Button>
                <Button
                  type="button"
                  variant="ghost"
                  size="sm"
                  onClick={() => void handleClearFilters()}
                >
                  Limpiar
                </Button>
              </div>
            </div>
          </form>

          {errorMsg && (
            <div className="rounded-xl border border-danger/40 bg-danger/10 px-4 py-3 text-sm text-red-300">
              {errorMsg}
            </div>
          )}

          {loading ? (
            <Spinner fullHeight label="Ejecutando modelos Scikit-learn sobre tu filtro..." />
          ) : data ? (
            <>
              <section className="dv-panel flex flex-wrap items-center justify-between gap-4 p-4">
                <div className="flex flex-wrap items-center gap-4 text-xs">
                  <div className="flex items-center gap-2 text-cyan-300">
                    <Cpu className="h-4 w-4" />
                    <span className="font-semibold">{data.model_metrics.forecast_model}</span>
                  </div>
                  <span className="font-mono text-slate-300">
                    R²:{" "}
                    {data.model_metrics.r2 !== null ? data.model_metrics.r2.toFixed(3) : "N/A"} ·
                    MAE:{" "}
                    {data.model_metrics.mae_kwh !== null
                      ? `${data.model_metrics.mae_kwh.toFixed(2)} kWh`
                      : "N/A"}{" "}
                    · RMSE:{" "}
                    {data.model_metrics.rmse_kwh !== null
                      ? `${data.model_metrics.rmse_kwh.toFixed(2)} kWh`
                      : "N/A"}
                  </span>
                  {data.kpis.thermal_correlation_r !== null && (
                    <span className="flex items-center gap-1 font-mono text-amber-300">
                      <Thermometer className="h-3.5 w-3.5" />r térmica ={" "}
                      {data.kpis.thermal_correlation_r.toFixed(2)}
                    </span>
                  )}
                </div>

                <Button
                  variant="secondary"
                  size="sm"
                  isLoading={retraining}
                  icon={<RefreshCw className="h-3.5 w-3.5" />}
                  onClick={() => void handleRetrain()}
                >
                  Re-entrenar ML
                </Button>
              </section>

              <section className="dv-panel p-5">
                <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
                  <div>
                    <h2 className="text-base font-semibold text-slate-100">
                      Tendencia Histórica y Pronóstico ({data.forecast.horizon_days} días)
                    </h2>
                    <p className="text-xs text-slate-400">{data.forecast.peak_alert_message}</p>
                  </div>
                  <Badge variant="cyan">
                    Total proyectado: {data.forecast.predicted_total_kwh.toFixed(0)} kWh
                  </Badge>
                </div>
                <LoadForecastChart
                  trendSeries={data.trend_series}
                  forecastPoints={data.forecast.daily_points}
                  showForecast
                  heightClass="h-80"
                />
              </section>

              <section className="grid gap-6 lg:grid-cols-2">
                <div className="dv-panel p-5">
                  <div className="mb-4 flex items-center justify-between">
                    <h2 className="text-base font-semibold text-slate-100">
                      Comparativa de Consumo y Costo
                    </h2>
                    <div className="flex rounded-lg border border-subtle bg-surface p-0.5 text-xs">
                      <button
                        type="button"
                        onClick={() => setChartMode("zones")}
                        className={`rounded-md px-2.5 py-1 ${
                          chartMode === "zones" ? "bg-elevated text-slate-100" : "text-slate-400"
                        }`}
                      >
                        Por Zonas
                      </button>
                      <button
                        type="button"
                        onClick={() => setChartMode("tariffs")}
                        className={`rounded-md px-2.5 py-1 ${
                          chartMode === "tariffs" ? "bg-elevated text-slate-100" : "text-slate-400"
                        }`}
                      >
                        Por Tarifas
                      </button>
                    </div>
                  </div>
                  <ZoneBarChart
                    zones={data.zone_breakdown}
                    tariffs={data.tariff_breakdown}
                    mode={chartMode}
                  />
                </div>

                <div className="dv-panel p-5">
                  <h2 className="mb-1 text-base font-semibold text-slate-100">
                    Mapa de Calor Semanal (Día × Franja 4h)
                  </h2>
                  <p className="mb-4 text-xs text-slate-400">
                    Intensidad promedio en kWh para localizar consumo nocturno 00–04h
                  </p>
                  <WasteHeatmap heatmap={data.heatmap} />
                </div>
              </section>

              {data.forecast.cluster_profiles.length > 0 && (
                <section className="dv-panel space-y-3 p-5">
                  <h2 className="flex items-center gap-2 text-base font-semibold text-slate-100">
                    <Layers className="h-4 w-4 text-cyan-400" />
                    Perfiles Diarios Descubiertos (K-Means Clustering)
                  </h2>
                  <div className="grid gap-3 sm:grid-cols-3">
                    {data.forecast.cluster_profiles.map((cluster, idx) => (
                      <div
                        key={cluster.cluster_id ?? idx}
                        className="rounded-xl border border-subtle bg-surface/75 p-4 text-xs"
                      >
                        <p className="font-semibold text-slate-100">
                          {cluster.label ?? `Cluster #${idx + 1}`}
                        </p>
                        <p className="mt-2 font-mono text-lg font-bold text-emerald-300">
                          {(cluster.avg_daily_kwh ?? 0).toLocaleString("es-CO")} kWh/día
                        </p>
                        <p className="mt-1 text-slate-400">
                          Frecuencia observada: {cluster.days_count ?? 0} días
                        </p>
                      </div>
                    ))}
                  </div>
                </section>
              )}

              <section className="dv-panel space-y-4 p-5">
                <div className="flex flex-wrap items-center justify-between gap-3">
                  <div className="flex items-center gap-2">
                    <h2 className="flex items-center gap-2 text-base font-semibold text-slate-100">
                      <AlertTriangle className="h-4 w-4 text-amber-400" />
                      Anomalías Detectadas por {data.model_metrics.anomaly_model}
                    </h2>
                    <Badge variant="danger">{filteredAnomalies.length} eventos</Badge>
                  </div>

                  <div className="flex flex-wrap items-center gap-2">
                    <div className="relative">
                      <Search className="pointer-events-none absolute left-2.5 top-2 h-3.5 w-3.5 text-slate-400" />
                      <input
                        type="text"
                        value={anomalyQuery}
                        onChange={(e) => setAnomalyQuery(e.target.value)}
                        placeholder="Buscar zona o categoría..."
                        className="dv-input py-1.5 pl-8 text-xs w-48"
                      />
                    </div>
                    <select
                      aria-label="Filtrar por severidad"
                      value={severityFilter}
                      onChange={(e) =>
                        setSeverityFilter(e.target.value as "all" | "crítica" | "advertencia")
                      }
                      className="dv-input py-1.5 text-xs w-36"
                    >
                      <option value="all">Todas</option>
                      <option value="crítica">Solo críticas</option>
                      <option value="advertencia">Advertencias</option>
                    </select>
                    <Button
                      variant="secondary"
                      size="sm"
                      disabled={filteredAnomalies.length === 0}
                      icon={<Download className="h-3.5 w-3.5" />}
                      onClick={handleExportAnomaliesCsv}
                    >
                      Exportar CSV
                    </Button>
                  </div>
                </div>
                <DataTable
                  columns={anomalyColumns}
                  rows={filteredAnomalies}
                  rowKey={(a, idx) => `${a.timestamp}-${a.zona_circuito}-${idx}`}
                  emptyMessage="Sin anomalías registradas bajo los filtros actuales."
                />
              </section>
            </>
          ) : null}
        </>
      )}
    </DashboardLayout>
  );
}
