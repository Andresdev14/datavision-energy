import { useEffect, useState, type FormEvent } from "react";
import { useNavigate } from "react-router-dom";
import { ArrowRight, CheckCircle2, Filter, Layers, Sparkles } from "lucide-react";
import { KpiCard } from "../components/cards/KpiCard";
import { Badge } from "../components/common/Badge";
import { Button } from "../components/common/Button";
import { EmptyDatasetState } from "../components/common/EmptyDatasetState";
import { Spinner } from "../components/common/Spinner";
import { DataTable, type TableColumn } from "../components/tables/DataTable";
import { useAppContext } from "../hooks/useAppContext";
import type {
  CleaningExecutionResponse,
  CleaningJobSummary,
  CleaningOptionsRequest,
  DatasetProfileResponse,
  VariableProfileItem,
} from "../interfaces";
import { DashboardLayout } from "../layouts/DashboardLayout";
import { processingService } from "../services/processingService";

export function DataProcessingPage() {
  const navigate = useNavigate();
  const { activeDatasetId, activeDataset, refreshDatasets } = useAppContext();

  const [profile, setProfile] = useState<DatasetProfileResponse | null>(null);
  const [history, setHistory] = useState<CleaningJobSummary[]>([]);
  const [useProcessed, setUseProcessed] = useState(false);
  const [loading, setLoading] = useState(false);
  const [cleaning, setCleaning] = useState(false);
  const [lastResult, setLastResult] = useState<CleaningExecutionResponse | null>(null);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  const [options, setOptions] = useState<CleaningOptionsRequest>({
    impute_missing: true,
    numeric_imputation: "interpolate",
    remove_duplicates: true,
    handle_outliers: true,
    iqr_multiplier: 2.5,
    normalize_timestamps_and_tariffs: true,
    prepare_ml_features: true,
  });

  useEffect(() => {
    let mounted = true;
    async function loadProfileAndHistory() {
      if (!activeDatasetId) {
        setProfile(null);
        setHistory([]);
        return;
      }
      setLoading(true);
      setErrorMsg(null);
      try {
        const [prof, hist] = await Promise.all([
          processingService.getProfile(activeDatasetId, useProcessed),
          processingService.getHistory(activeDatasetId),
        ]);
        if (mounted) {
          setProfile(prof);
          setHistory(hist);
        }
      } catch (err) {
        if (mounted) {
          setErrorMsg(
            err instanceof Error ? err.message : "No se pudo cargar el perfil estadístico."
          );
        }
      } finally {
        if (mounted) setLoading(false);
      }
    }
    void loadProfileAndHistory();
    return () => {
      mounted = false;
    };
  }, [activeDatasetId, useProcessed]);

  async function handleRunCleaning(e: FormEvent) {
    e.preventDefault();
    if (!activeDatasetId) return;
    setCleaning(true);
    setErrorMsg(null);
    try {
      const result = await processingService.runCleaning(activeDatasetId, options);
      setLastResult(result);
      setUseProcessed(true);
      await refreshDatasets(activeDatasetId);
      const [prof, hist] = await Promise.all([
        processingService.getProfile(activeDatasetId, true),
        processingService.getHistory(activeDatasetId),
      ]);
      setProfile(prof);
      setHistory(hist);
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Error ejecutando pipeline de limpieza.");
    } finally {
      setCleaning(false);
    }
  }

  const variableColumns: TableColumn<VariableProfileItem>[] = [
    {
      key: "name",
      header: "Variable",
      render: (v) => <span className="font-mono font-medium text-slate-100">{v.name}</span>,
    },
    {
      key: "semantic",
      header: "Tipo",
      render: (v) => (
        <Badge
          variant={
            v.semantic_type === "numeric"
              ? "cyan"
              : v.semantic_type === "datetime"
                ? "violet"
                : "neutral"
          }
        >
          {v.semantic_type}
        </Badge>
      ),
    },
    {
      key: "nulls",
      header: "Nulos",
      align: "right",
      render: (v) => (
        <span className={v.null_count > 0 ? "font-mono text-amber-300" : "font-mono text-slate-300"}>
          {v.null_count} ({v.null_pct.toFixed(1)}%)
        </span>
      ),
    },
    {
      key: "outliers",
      header: "Outliers IQR",
      align: "right",
      render: (v) => (
        <span
          className={v.outlier_count > 0 ? "font-mono text-red-300" : "font-mono text-slate-300"}
        >
          {v.outlier_count}
        </span>
      ),
    },
    {
      key: "range",
      header: "Rango / Frecuencia",
      render: (v) => <span className="text-xs text-slate-300">{v.range_or_top}</span>,
    },
    {
      key: "status",
      header: "Calidad",
      render: (v) => (
        <Badge variant={v.quality_status.includes("OK") || v.quality_status.includes("Limpia") ? "emerald" : "amber"}>
          {v.quality_status}
        </Badge>
      ),
    },
  ];

  return (
    <DashboardLayout
      title="Procesamiento y Limpieza de Datos"
      subtitle="Diagnóstico de valores faltantes, duplicados, outliers IQR y variables derivadas para ML"
    >
      {!activeDataset ? (
        <EmptyDatasetState />
      ) : loading && !profile ? (
        <Spinner fullHeight label="Perfilando variables con Pandas y NumPy..." />
      ) : (
        <>
          {errorMsg && (
            <div className="rounded-xl border border-danger/40 bg-danger/10 px-4 py-3 text-sm text-red-300">
              {errorMsg}
            </div>
          )}

          {profile && (
            <section className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
              <KpiCard
                title="Completitud del Dataset"
                value={`${profile.completeness_pct.toFixed(1)}%`}
                subtitle={`Versión perfilada: ${profile.version_profiled}`}
                accent="emerald"
                icon={<CheckCircle2 className="h-5 w-5" />}
              />
              <KpiCard
                title="Celdas Faltantes"
                value={String(profile.missing_cells_total)}
                subtitle={`${profile.row_count} filas x ${profile.column_count} columnas`}
                accent={profile.missing_cells_total > 0 ? "amber" : "cyan"}
                icon={<Filter className="h-5 w-5" />}
              />
              <KpiCard
                title="Filas Duplicadas"
                value={String(profile.duplicate_rows)}
                subtitle="Detección exacta sobre registros"
                accent={profile.duplicate_rows > 0 ? "amber" : "cyan"}
                icon={<Layers className="h-5 w-5" />}
              />
              <KpiCard
                title="Outliers Estadísticos"
                value={String(profile.outlier_cells_total)}
                subtitle="Evaluados mediante rango IQR"
                accent={profile.outlier_cells_total > 0 ? "danger" : "emerald"}
                icon={<Sparkles className="h-5 w-5" />}
              />
            </section>
          )}

          {lastResult && (
            <div className="dv-panel border-emerald-500/40 bg-emerald-500/10 p-4 text-sm">
              <div className="flex flex-wrap items-center justify-between gap-3">
                <div>
                  <p className="font-semibold text-emerald-300">
                    Limpieza completada: {lastResult.completeness_before.toFixed(1)}% →{" "}
                    {lastResult.completeness_after.toFixed(1)}% de completitud
                  </p>
                  <p className="mt-1 text-xs text-slate-300">
                    Filas: {lastResult.rows_before} → {lastResult.rows_after} · Columnas agregadas:{" "}
                    {lastResult.columns_added.length > 0
                      ? lastResult.columns_added.join(", ")
                      : "Ninguna"}
                  </p>
                </div>
                <Button
                  variant="primary"
                  size="sm"
                  icon={<ArrowRight className="h-4 w-4" />}
                  onClick={() => navigate("/analytics")}
                >
                  Ir a Análisis y Predicciones
                </Button>
              </div>
            </div>
          )}

          <section className="grid gap-6 lg:grid-cols-3">
            <form onSubmit={(e) => void handleRunCleaning(e)} className="dv-panel space-y-4 p-5">
              <h2 className="text-base font-semibold text-slate-100">
                Reglas del Pipeline Pandas/NumPy
              </h2>

              <label className="flex items-center justify-between gap-2 rounded-lg border border-subtle bg-surface/70 px-3 py-2.5 text-xs">
                <span>Imputar valores faltantes</span>
                <input
                  type="checkbox"
                  checked={options.impute_missing}
                  onChange={(e) =>
                    setOptions((prev) => ({ ...prev, impute_missing: e.target.checked }))
                  }
                  className="h-4 w-4 accent-emerald-500"
                />
              </label>

              <div>
                <label htmlFor="imp-strategy" className="mb-1 block text-xs text-slate-300">
                  Estrategia de imputación numérica
                </label>
                <select
                  id="imp-strategy"
                  value={options.numeric_imputation}
                  onChange={(e) =>
                    setOptions((prev) => ({
                      ...prev,
                      numeric_imputation: e.target.value as "interpolate" | "median" | "mean",
                    }))
                  }
                  className="dv-input text-xs"
                >
                  <option value="interpolate">Interpolación temporal lineal</option>
                  <option value="median">Mediana estadística</option>
                  <option value="mean">Media aritmética</option>
                </select>
              </div>

              <label className="flex items-center justify-between gap-2 rounded-lg border border-subtle bg-surface/70 px-3 py-2.5 text-xs">
                <span>Eliminar registros duplicados</span>
                <input
                  type="checkbox"
                  checked={options.remove_duplicates}
                  onChange={(e) =>
                    setOptions((prev) => ({ ...prev, remove_duplicates: e.target.checked }))
                  }
                  className="h-4 w-4 accent-emerald-500"
                />
              </label>

              <label className="flex items-center justify-between gap-2 rounded-lg border border-subtle bg-surface/70 px-3 py-2.5 text-xs">
                <span>Suavizar outliers extremos (IQR)</span>
                <input
                  type="checkbox"
                  checked={options.handle_outliers}
                  onChange={(e) =>
                    setOptions((prev) => ({ ...prev, handle_outliers: e.target.checked }))
                  }
                  className="h-4 w-4 accent-emerald-500"
                />
              </label>

              <div>
                <label htmlFor="iqr-range" className="mb-1 flex justify-between text-xs text-slate-300">
                  <span>Multiplicador IQR</span>
                  <span className="font-mono text-cyan-300">{options.iqr_multiplier.toFixed(1)}x</span>
                </label>
                <input
                  id="iqr-range"
                  type="range"
                  min={1.5}
                  max={5}
                  step={0.5}
                  value={options.iqr_multiplier}
                  onChange={(e) =>
                    setOptions((prev) => ({ ...prev, iqr_multiplier: Number(e.target.value) }))
                  }
                  className="w-full accent-emerald-500"
                />
              </div>

              <label className="flex items-center justify-between gap-2 rounded-lg border border-subtle bg-surface/70 px-3 py-2.5 text-xs">
                <span>Normalizar timestamps y tarifas horarias</span>
                <input
                  type="checkbox"
                  checked={options.normalize_timestamps_and_tariffs}
                  onChange={(e) =>
                    setOptions((prev) => ({
                      ...prev,
                      normalize_timestamps_and_tariffs: e.target.checked,
                    }))
                  }
                  className="h-4 w-4 accent-emerald-500"
                />
              </label>

              <label className="flex items-center justify-between gap-2 rounded-lg border border-subtle bg-surface/70 px-3 py-2.5 text-xs">
                <span>Generar features ML (hora, fin de semana)</span>
                <input
                  type="checkbox"
                  checked={options.prepare_ml_features}
                  onChange={(e) =>
                    setOptions((prev) => ({ ...prev, prepare_ml_features: e.target.checked }))
                  }
                  className="h-4 w-4 accent-emerald-500"
                />
              </label>

              <Button type="submit" variant="primary" size="lg" isLoading={cleaning} className="w-full">
                Ejecutar limpieza y preparar dataset
              </Button>
            </form>

            <div className="dv-panel space-y-4 p-5 lg:col-span-2">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <h2 className="text-base font-semibold text-slate-100">Perfilado por Variable</h2>
                <div className="flex items-center gap-1 rounded-lg border border-subtle bg-surface p-1 text-xs">
                  <button
                    type="button"
                    onClick={() => setUseProcessed(false)}
                    className={`rounded-md px-2.5 py-1 ${
                      !useProcessed ? "bg-elevated text-slate-100" : "text-slate-400"
                    }`}
                  >
                    Versión Raw
                  </button>
                  <button
                    type="button"
                    onClick={() => setUseProcessed(true)}
                    className={`rounded-md px-2.5 py-1 ${
                      useProcessed ? "bg-emerald-500/20 text-emerald-300" : "text-slate-400"
                    }`}
                  >
                    Versión Procesada
                  </button>
                </div>
              </div>

              <DataTable
                columns={variableColumns}
                rows={profile?.variables ?? []}
                rowKey={(row) => row.name}
              />

              {history.length > 0 && (
                <div className="pt-2">
                  <h3 className="mb-2 text-xs font-semibold uppercase tracking-wider text-slate-400">
                    Historial de Ejecuciones de Limpieza
                  </h3>
                  <div className="space-y-2">
                    {history.slice(0, 3).map((job) => (
                      <div
                        key={job.id}
                        className="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-subtle bg-surface/70 px-3 py-2 text-xs"
                      >
                        <span className="font-mono text-slate-200">
                          Job #{job.id} · {job.missing_filled_count} imputados ·{" "}
                          {job.duplicates_removed} dup. · {job.outliers_handled} outliers
                        </span>
                        <Badge variant="emerald">{job.completeness_after.toFixed(1)}% completo</Badge>
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </div>
          </section>
        </>
      )}
    </DashboardLayout>
  );
}
