import { useEffect, useState, type FormEvent } from "react";
import {
  Building2,
  GitCompareArrows,
  Leaf,
  PiggyBank,
  SlidersHorizontal,
  Sparkles,
  Sun,
  TrendingUp,
} from "lucide-react";
import { KpiCard } from "../components/cards/KpiCard";
import { SimulationCurveChart } from "../components/charts/SimulationCurveChart";
import { Badge } from "../components/common/Badge";
import { Button } from "../components/common/Button";
import { EmptyDatasetState } from "../components/common/EmptyDatasetState";
import { Spinner } from "../components/common/Spinner";
import { DataTable, type TableColumn } from "../components/tables/DataTable";
import { useAppContext } from "../hooks/useAppContext";
import type {
  DatasetComparisonResponse,
  WhatIfSimulationRequest,
  WhatIfSimulationResponse,
  ZoneComparisonRow,
} from "../interfaces";
import { DashboardLayout } from "../layouts/DashboardLayout";
import { analyticsService } from "../services/analyticsService";
import { datasetService } from "../services/datasetService";

type PageTab = "simulator" | "benchmark";

export function SimulatorBenchmarkPage() {
  const { datasets, activeDataset, activeDatasetId, refreshDatasets } = useAppContext();

  const [tab, setTab] = useState<PageTab>("simulator");

  // Estado Simulador What-If
  const [params, setParams] = useState<WhatIfSimulationRequest>({
    night_hvac_reduction_pct: 75,
    peak_load_shift_pct: 30,
    solar_pv_capacity_kwp: 80,
    target_power_factor: 0.96,
    capex_investment_usd: 18500,
  });
  const [simResult, setSimResult] = useState<WhatIfSimulationResponse | null>(null);
  const [simLoading, setSimLoading] = useState(false);
  const [simError, setSimError] = useState<string | null>(null);

  // Estado Comparador Multi-Sede
  const [datasetAId, setDatasetAId] = useState<number>(activeDatasetId ?? 0);
  const [datasetBId, setDatasetBId] = useState<number>(0);
  const [comparison, setComparison] = useState<DatasetComparisonResponse | null>(null);
  const [compLoading, setCompLoading] = useState(false);
  const [loadingBenchmarkSample, setLoadingBenchmarkSample] = useState(false);
  const [compError, setCompError] = useState<string | null>(null);

  useEffect(() => {
    if (activeDatasetId) {
      setDatasetAId(activeDatasetId);
      const other = datasets.find((d) => d.id !== activeDatasetId);
      setDatasetBId(other?.id ?? activeDatasetId);
    }
  }, [activeDatasetId, datasets]);

  useEffect(() => {
    let mounted = true;
    async function runInitialSimulation() {
      if (!activeDatasetId) {
        setSimResult(null);
        return;
      }
      setSimLoading(true);
      setSimError(null);
      try {
        const res = await analyticsService.simulateWhatIf(activeDatasetId, params);
        if (mounted) setSimResult(res);
      } catch (err) {
        if (mounted) {
          setSimError(err instanceof Error ? err.message : "No se pudo ejecutar la simulación.");
        }
      } finally {
        if (mounted) setSimLoading(false);
      }
    }
    void runInitialSimulation();
    return () => {
      mounted = false;
    };
    // Solo al cambiar de dataset activo; los re-cálculos manuales usan handleSimulateSubmit
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [activeDatasetId]);

  async function handleSimulateSubmit(e: FormEvent) {
    e.preventDefault();
    if (!activeDatasetId) return;
    setSimLoading(true);
    setSimError(null);
    try {
      const res = await analyticsService.simulateWhatIf(activeDatasetId, params);
      setSimResult(res);
    } catch (err) {
      setSimError(err instanceof Error ? err.message : "Error recalculando escenario.");
    } finally {
      setSimLoading(false);
    }
  }

  async function handleCompareSubmit(e: FormEvent) {
    e.preventDefault();
    if (!datasetAId || !datasetBId) return;
    setCompLoading(true);
    setCompError(null);
    try {
      const res = await analyticsService.compareDatasets(datasetAId, datasetBId);
      setComparison(res);
    } catch (err) {
      setCompError(err instanceof Error ? err.message : "No se pudieron comparar los datasets.");
    } finally {
      setCompLoading(false);
    }
  }

  async function handleLoadBenchmarkSite() {
    setLoadingBenchmarkSample(true);
    setCompError(null);
    try {
      const created = await datasetService.loadBenchmark();
      await refreshDatasets(activeDatasetId ?? created.dataset.id);
      setDatasetBId(created.dataset.id);
      if (datasetAId) {
        const res = await analyticsService.compareDatasets(datasetAId, created.dataset.id);
        setComparison(res);
      }
    } catch (err) {
      setCompError(
        err instanceof Error ? err.message : "No se pudo cargar la segunda sede de demostración."
      );
    } finally {
      setLoadingBenchmarkSample(false);
    }
  }

  const comparisonColumns: TableColumn<ZoneComparisonRow>[] = [
    {
      key: "zone",
      header: "Zona / Circuito",
      render: (r) => <span className="font-medium text-slate-100">{r.zona_circuito}</span>,
    },
    {
      key: "a",
      header: "Sede A (kWh)",
      align: "right",
      render: (r) => <span className="font-mono">{r.dataset_a_kwh.toLocaleString("es-CO")}</span>,
    },
    {
      key: "b",
      header: "Sede B (kWh)",
      align: "right",
      render: (r) => <span className="font-mono">{r.dataset_b_kwh.toLocaleString("es-CO")}</span>,
    },
    {
      key: "delta",
      header: "Variación B vs A",
      align: "right",
      render: (r) => (
        <Badge variant={r.delta_pct <= 0 ? "emerald" : "amber"}>
          {`${r.delta_pct >= 0 ? "+" : ""}${r.delta_pct.toFixed(1)}%`}
        </Badge>
      ),
    },
  ];

  return (
    <DashboardLayout
      title="Simulador ROI, Solar PV y Comparador Multi-Sede"
      subtitle="Modela escenarios What-If de eficiencia, retorno de inversión a 3 años y benchmarking entre plantas"
    >
      {!activeDataset ? (
        <EmptyDatasetState />
      ) : (
        <>
          <div className="flex flex-wrap items-center gap-2 rounded-xl border border-subtle bg-surface p-1.5 w-fit">
            <button
              type="button"
              onClick={() => setTab("simulator")}
              className={`flex items-center gap-2 rounded-lg px-4 py-2 text-xs font-semibold transition-colors ${
                tab === "simulator"
                  ? "bg-emerald-500 text-slate-950"
                  : "text-slate-300 hover:bg-elevated"
              }`}
            >
              <SlidersHorizontal className="h-3.5 w-3.5" />
              Simulador What-If & ROI Solar
            </button>
            <button
              type="button"
              onClick={() => setTab("benchmark")}
              className={`flex items-center gap-2 rounded-lg px-4 py-2 text-xs font-semibold transition-colors ${
                tab === "benchmark"
                  ? "bg-cyan-500 text-slate-950"
                  : "text-slate-300 hover:bg-elevated"
              }`}
            >
              <GitCompareArrows className="h-3.5 w-3.5" />
              Comparador Multi-Sede (Benchmarking)
            </button>
          </div>

          {tab === "simulator" && (
            <>
              {simError && (
                <div className="rounded-xl border border-danger/40 bg-danger/10 px-4 py-3 text-sm text-red-300">
                  {simError}
                </div>
              )}

              <section className="grid gap-6 lg:grid-cols-3">
                <form onSubmit={(e) => void handleSimulateSubmit(e)} className="dv-panel space-y-4 p-5">
                  <div className="flex items-center justify-between">
                    <h2 className="text-base font-semibold text-slate-100">
                      Parámetros de Optimización
                    </h2>
                    <Badge variant="emerald">What-If</Badge>
                  </div>

                  <div>
                    <label
                      htmlFor="slider-night"
                      className="mb-1 flex justify-between text-xs text-slate-300"
                    >
                      <span>Reducción carga nocturna HVAC</span>
                      <span className="font-mono text-emerald-300">
                        {params.night_hvac_reduction_pct}%
                      </span>
                    </label>
                    <input
                      id="slider-night"
                      type="range"
                      min={0}
                      max={100}
                      step={5}
                      value={params.night_hvac_reduction_pct}
                      onChange={(e) =>
                        setParams((prev) => ({
                          ...prev,
                          night_hvac_reduction_pct: Number(e.target.value),
                        }))
                      }
                      className="w-full accent-emerald-500"
                    />
                  </div>

                  <div>
                    <label
                      htmlFor="slider-shift"
                      className="mb-1 flex justify-between text-xs text-slate-300"
                    >
                      <span>Desplazamiento Pico → Valle</span>
                      <span className="font-mono text-cyan-300">{params.peak_load_shift_pct}%</span>
                    </label>
                    <input
                      id="slider-shift"
                      type="range"
                      min={0}
                      max={60}
                      step={5}
                      value={params.peak_load_shift_pct}
                      onChange={(e) =>
                        setParams((prev) => ({
                          ...prev,
                          peak_load_shift_pct: Number(e.target.value),
                        }))
                      }
                      className="w-full accent-cyan-500"
                    />
                  </div>

                  <div>
                    <label
                      htmlFor="slider-solar"
                      className="mb-1 flex justify-between text-xs text-slate-300"
                    >
                      <span>Capacidad Solar PV</span>
                      <span className="font-mono text-amber-300">
                        {params.solar_pv_capacity_kwp} kWp
                      </span>
                    </label>
                    <input
                      id="slider-solar"
                      type="range"
                      min={0}
                      max={250}
                      step={10}
                      value={params.solar_pv_capacity_kwp}
                      onChange={(e) =>
                        setParams((prev) => ({
                          ...prev,
                          solar_pv_capacity_kwp: Number(e.target.value),
                        }))
                      }
                      className="w-full accent-amber-500"
                    />
                  </div>

                  <div>
                    <label
                      htmlFor="slider-pf"
                      className="mb-1 flex justify-between text-xs text-slate-300"
                    >
                      <span>Meta Factor de Potencia (cos φ)</span>
                      <span className="font-mono text-violet-300">
                        {params.target_power_factor.toFixed(2)}
                      </span>
                    </label>
                    <input
                      id="slider-pf"
                      type="range"
                      min={0.85}
                      max={1.0}
                      step={0.01}
                      value={params.target_power_factor}
                      onChange={(e) =>
                        setParams((prev) => ({
                          ...prev,
                          target_power_factor: Number(e.target.value),
                        }))
                      }
                      className="w-full accent-violet-500"
                    />
                  </div>

                  <div>
                    <label htmlFor="capex-input" className="mb-1 block text-xs text-slate-300">
                      Inversión estimada (CAPEX USD)
                    </label>
                    <input
                      id="capex-input"
                      type="number"
                      min={0}
                      max={1000000}
                      step={500}
                      value={params.capex_investment_usd}
                      onChange={(e) =>
                        setParams((prev) => ({
                          ...prev,
                          capex_investment_usd: Math.max(0, Number(e.target.value)),
                        }))
                      }
                      className="dv-input font-mono text-xs"
                    />
                  </div>

                  <Button
                    type="submit"
                    variant="primary"
                    size="lg"
                    isLoading={simLoading}
                    icon={<Sparkles className="h-4 w-4" />}
                    className="w-full"
                  >
                    Simular escenario
                  </Button>
                </form>

                <div className="space-y-6 lg:col-span-2">
                  {simLoading && !simResult ? (
                    <Spinner label="Calculando proyección energética y ROI financiero..." />
                  ) : simResult ? (
                    <>
                      <div className="grid gap-4 sm:grid-cols-2">
                        <KpiCard
                          title="Ahorro Económico Proyectado"
                          value={`$${simResult.saved_monthly_usd.toFixed(2)}/mes`}
                          subtitle={`Ahorro anual: $${simResult.annual_savings_usd.toLocaleString(
                            "es-CO",
                            { minimumFractionDigits: 0, maximumFractionDigits: 0 }
                          )} USD`}
                          delta={`Penalidad reactiva evitada: $${simResult.reactive_penalty_avoided_usd.toFixed(2)}`}
                          deltaTone="positive"
                          accent="emerald"
                          icon={<PiggyBank className="h-5 w-5" />}
                        />
                        <KpiCard
                          title="Reducción de Demanda Mensual"
                          value={`${simResult.saved_monthly_kwh.toLocaleString("es-CO")} kWh`}
                          subtitle={`Base ${simResult.baseline_monthly_kwh.toFixed(0)} → ${simResult.projected_monthly_kwh.toFixed(0)} kWh`}
                          delta={`-${simResult.savings_pct.toFixed(1)}% de consumo`}
                          deltaTone="positive"
                          accent="cyan"
                          icon={<Sun className="h-5 w-5" />}
                        />
                        <KpiCard
                          title="Payback y ROI a 3 Años"
                          value={
                            simResult.payback_months !== null
                              ? `${simResult.payback_months.toFixed(1)} meses`
                              : "Inmediato"
                          }
                          subtitle={`Inversión CAPEX: $${params.capex_investment_usd.toLocaleString("es-CO")}`}
                          delta={`ROI 36m: ${simResult.roi_3yr_pct.toFixed(1)}%`}
                          deltaTone={simResult.roi_3yr_pct >= 0 ? "positive" : "negative"}
                          accent="amber"
                          icon={<TrendingUp className="h-5 w-5" />}
                        />
                        <KpiCard
                          title="Impacto Ambiental Mensual"
                          value={`${simResult.co2_avoided_monthly_kg.toFixed(1)} kg CO₂`}
                          subtitle={`Equivalente a ${simResult.equivalent_trees_planted} árboles/año`}
                          accent="violet"
                          icon={<Leaf className="h-5 w-5" />}
                        />
                      </div>

                      <div className="dv-panel p-5">
                        <h3 className="mb-1 text-base font-semibold text-slate-100">
                          Perfil Horario Promedio (24h): Base vs Escenario Optimizado
                        </h3>
                        <p className="mb-4 text-xs text-slate-400">
                          Visualiza el recorte de consumo fantasma nocturno y el desplazamiento solar
                          durante el día.
                        </p>
                        <SimulationCurveChart points={simResult.hourly_profile} />
                      </div>

                      <div className="dv-panel p-5">
                        <h3 className="mb-3 text-sm font-semibold text-slate-100">
                          Desglose por Palanca de Ahorro
                        </h3>
                        <div className="grid gap-3 sm:grid-cols-2">
                          {simResult.levers.map((item) => (
                            <div
                              key={item.lever}
                              className="rounded-xl border border-subtle bg-surface/75 p-3.5 text-xs"
                            >
                              <p className="font-semibold text-slate-100">{item.lever}</p>
                              <div className="mt-2 flex items-center justify-between font-mono">
                                <span className="text-cyan-300">
                                  {item.saved_kwh_month.toFixed(1)} kWh/mes
                                </span>
                                <span className="text-emerald-300">
                                  {`$${item.saved_usd_month.toFixed(2)}/mes`}
                                </span>
                              </div>
                            </div>
                          ))}
                        </div>
                      </div>
                    </>
                  ) : null}
                </div>
              </section>
            </>
          )}

          {tab === "benchmark" && (
            <section className="space-y-6">
              {compError && (
                <div className="rounded-xl border border-danger/40 bg-danger/10 px-4 py-3 text-sm text-red-300">
                  {compError}
                </div>
              )}

              <form onSubmit={(e) => void handleCompareSubmit(e)} className="dv-panel space-y-4 p-5">
                <div className="flex flex-wrap items-center justify-between gap-3">
                  <div>
                    <h2 className="flex items-center gap-2 text-base font-semibold text-slate-100">
                      <Building2 className="h-4 w-4 text-cyan-400" />
                      Comparativa entre Sedes / Conjuntos de Datos
                    </h2>
                    <p className="text-xs text-slate-400">
                      Compara consumo total, desperdicio fantasma, picos y participación por circuito.
                    </p>
                  </div>
                  <Button
                    type="button"
                    variant="secondary"
                    size="sm"
                    isLoading={loadingBenchmarkSample}
                    icon={<Sparkles className="h-3.5 w-3.5 text-cyan-400" />}
                    onClick={() => void handleLoadBenchmarkSite()}
                  >
                    Cargar 2ª Sede Demo (Sede Logística Sur)
                  </Button>
                </div>

                <div className="grid gap-3 md:grid-cols-[1fr_1fr_auto]">
                  <div>
                    <label htmlFor="ds-a" className="mb-1 block text-xs text-slate-400">
                      Sede / Dataset A (Referencia)
                    </label>
                    <select
                      id="ds-a"
                      value={datasetAId}
                      onChange={(e) => setDatasetAId(Number(e.target.value))}
                      className="dv-input text-xs"
                    >
                      {datasets.map((ds) => (
                        <option key={ds.id} value={ds.id}>
                          {ds.name} ({ds.row_count} filas)
                        </option>
                      ))}
                    </select>
                  </div>

                  <div>
                    <label htmlFor="ds-b" className="mb-1 block text-xs text-slate-400">
                      Sede / Dataset B (Comparado)
                    </label>
                    <select
                      id="ds-b"
                      value={datasetBId}
                      onChange={(e) => setDatasetBId(Number(e.target.value))}
                      className="dv-input text-xs"
                    >
                      {datasets.map((ds) => (
                        <option key={ds.id} value={ds.id}>
                          {ds.name} ({ds.row_count} filas)
                        </option>
                      ))}
                    </select>
                  </div>

                  <div className="flex items-end">
                    <Button type="submit" variant="primary" isLoading={compLoading}>
                      Comparar sedes
                    </Button>
                  </div>
                </div>
              </form>

              {compLoading ? (
                <Spinner label="Ejecutando benchmarking multi-sede..." />
              ) : comparison ? (
                <>
                  <div className="dv-panel border-emerald-500/40 bg-emerald-500/10 p-4">
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <p className="text-sm font-semibold text-emerald-300">
                        Mejor eficiencia relativa: {comparison.efficiency_winner}
                      </p>
                      <Badge variant="cyan">Benchmarking Activo</Badge>
                    </div>
                    <p className="mt-1 text-xs text-slate-200">{comparison.executive_verdict}</p>
                  </div>

                  <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
                    <KpiCard
                      title="Diferencia Consumo Total"
                      value={`${comparison.kwh_delta_pct >= 0 ? "+" : ""}${comparison.kwh_delta_pct.toFixed(1)}%`}
                      subtitle={`A: ${comparison.kpis_a.total_kwh.toFixed(0)} · B: ${comparison.kpis_b.total_kwh.toFixed(0)} kWh`}
                      accent="cyan"
                      icon={<GitCompareArrows className="h-5 w-5" />}
                    />
                    <KpiCard
                      title="Diferencia Costo"
                      value={`${comparison.cost_delta_pct >= 0 ? "+" : ""}${comparison.cost_delta_pct.toFixed(1)}%`}
                      subtitle={`A: $${comparison.kpis_a.estimated_cost_usd.toFixed(0)} · B: $${comparison.kpis_b.estimated_cost_usd.toFixed(0)}`}
                      accent="emerald"
                      icon={<PiggyBank className="h-5 w-5" />}
                    />
                    <KpiCard
                      title="Diferencia Demanda Pico"
                      value={`${comparison.peak_kw_delta_pct >= 0 ? "+" : ""}${comparison.peak_kw_delta_pct.toFixed(1)}%`}
                      subtitle={`A: ${comparison.kpis_a.peak_demand_kw.toFixed(1)} kW · B: ${comparison.kpis_b.peak_demand_kw.toFixed(1)} kW`}
                      accent="amber"
                      icon={<TrendingUp className="h-5 w-5" />}
                    />
                    <KpiCard
                      title="Desperdicio Fantasma"
                      value={`${comparison.phantom_waste_delta_pct >= 0 ? "+" : ""}${comparison.phantom_waste_delta_pct.toFixed(1)}%`}
                      subtitle={`A: ${comparison.kpis_a.phantom_waste_kwh.toFixed(0)} · B: ${comparison.kpis_b.phantom_waste_kwh.toFixed(0)} kWh`}
                      accent="danger"
                      icon={<Building2 className="h-5 w-5" />}
                    />
                  </div>

                  <div className="dv-panel space-y-3 p-5">
                    <h3 className="text-base font-semibold text-slate-100">
                      Matriz Comparativa por Circuito ({comparison.dataset_a_name} vs{" "}
                      {comparison.dataset_b_name})
                    </h3>
                    <DataTable
                      columns={comparisonColumns}
                      rows={comparison.zone_comparison}
                      rowKey={(row) => row.zona_circuito}
                    />
                  </div>
                </>
              ) : null}
            </section>
          )}
        </>
      )}
    </DashboardLayout>
  );
}
