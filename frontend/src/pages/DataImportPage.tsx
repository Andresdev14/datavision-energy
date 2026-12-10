import { useEffect, useState, type ChangeEvent, type FormEvent } from "react";
import { useNavigate } from "react-router-dom";
import {
  ArrowRight,
  CloudSun,
  FileSpreadsheet,
  Sparkles,
  Trash2,
  UploadCloud,
} from "lucide-react";
import { Badge } from "../components/common/Badge";
import { Button } from "../components/common/Button";
import { Spinner } from "../components/common/Spinner";
import { useAppContext } from "../hooks/useAppContext";
import type { DatasetPreviewResponse, DatasetSchemaSummary } from "../interfaces";
import { DashboardLayout } from "../layouts/DashboardLayout";
import { datasetService } from "../services/datasetService";

export function DataImportPage() {
  const navigate = useNavigate();
  const { datasets, activeDataset, activeDatasetId, setActiveDatasetId, refreshDatasets } =
    useAppContext();

  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [customName, setCustomName] = useState("");
  const [uploading, setUploading] = useState(false);
  const [loadingSample, setLoadingSample] = useState(false);
  const [syncingExternal, setSyncingExternal] = useState(false);
  const [latitude, setLatitude] = useState("4.7110");
  const [longitude, setLongitude] = useState("-74.0721");
  const [preview, setPreview] = useState<DatasetPreviewResponse | null>(null);
  const [loadingPreview, setLoadingPreview] = useState(false);
  const [statusMessage, setStatusMessage] = useState<string | null>(null);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  useEffect(() => {
    let mounted = true;
    async function loadPreview() {
      if (!activeDatasetId) {
        setPreview(null);
        return;
      }
      setLoadingPreview(true);
      try {
        const res = await datasetService.preview(activeDatasetId, "auto", 12, 0);
        if (mounted) setPreview(res);
      } catch {
        if (mounted) setPreview(null);
      } finally {
        if (mounted) setLoadingPreview(false);
      }
    }
    void loadPreview();
    return () => {
      mounted = false;
    };
  }, [activeDatasetId]);

  function handleFileChange(e: ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0] ?? null;
    setSelectedFile(file);
    if (file && !customName) {
      setCustomName(file.name.replace(/\.(csv|xlsx|xls)$/i, ""));
    }
  }

  async function handleUploadSubmit(e: FormEvent) {
    e.preventDefault();
    if (!selectedFile) {
      setErrorMsg("Selecciona un archivo CSV o Excel (.xlsx/.xls) antes de importar.");
      return;
    }
    setUploading(true);
    setErrorMsg(null);
    setStatusMessage(null);
    try {
      const res = await datasetService.uploadFile(selectedFile, customName);
      await refreshDatasets(res.dataset.id);
      setSelectedFile(null);
      setCustomName("");
      setStatusMessage(
        `Dataset '${res.dataset.name}' importado correctamente (${res.dataset.row_count} filas).`
      );
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Error importando archivo.");
    } finally {
      setUploading(false);
    }
  }

  async function handleLoadSample() {
    setLoadingSample(true);
    setErrorMsg(null);
    setStatusMessage(null);
    try {
      const res = await datasetService.loadSample();
      await refreshDatasets(res.dataset.id);
      setStatusMessage(
        `Dataset de demostración '${res.dataset.name}' cargado (${res.dataset.row_count} registros horarios).`
      );
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Error cargando dataset de muestra.");
    } finally {
      setLoadingSample(false);
    }
  }

  async function handleSyncExternal(e: FormEvent) {
    e.preventDefault();
    if (!activeDatasetId) return;
    setSyncingExternal(true);
    setErrorMsg(null);
    setStatusMessage(null);
    try {
      const res = await datasetService.syncExternal(activeDatasetId, {
        latitude: Number(latitude) || 4.711,
        longitude: Number(longitude) || -74.0721,
        sync_weather: true,
        enrich_tariffs: true,
      });
      await refreshDatasets(res.dataset.id);
      const prev = await datasetService.preview(res.dataset.id, "auto", 12, 0);
      setPreview(prev);
      setStatusMessage(res.message);
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Error sincronizando fuente externa.");
    } finally {
      setSyncingExternal(false);
    }
  }

  async function handleDeleteDataset(datasetId: number) {
    setErrorMsg(null);
    try {
      await datasetService.remove(datasetId);
      await refreshDatasets();
      setStatusMessage("Dataset eliminado.");
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "No se pudo eliminar el dataset.");
    }
  }

  const schemaSummary = activeDataset?.schema_summary as Partial<DatasetSchemaSummary> | undefined;

  return (
    <DashboardLayout
      title="Importación de Datos Energéticos"
      subtitle="Carga archivos CSV/Excel, consulta APIs climáticas Open-Meteo y valida el esquema"
    >
      {errorMsg && (
        <div className="rounded-xl border border-danger/40 bg-danger/10 px-4 py-3 text-sm text-red-300">
          {errorMsg}
        </div>
      )}
      {statusMessage && (
        <div className="rounded-xl border border-emerald-500/40 bg-emerald-500/10 px-4 py-3 text-sm text-emerald-300">
          {statusMessage}
        </div>
      )}

      <section className="grid gap-6 lg:grid-cols-3">
        <form onSubmit={(e) => void handleUploadSubmit(e)} className="dv-panel space-y-4 p-5 lg:col-span-2">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h2 className="flex items-center gap-2 text-base font-semibold text-slate-100">
              <UploadCloud className="h-5 w-5 text-emerald-400" />
              Importar CSV o Excel (.xlsx / .xls)
            </h2>
            <Button
              variant="secondary"
              size="sm"
              isLoading={loadingSample}
              icon={<Sparkles className="h-3.5 w-3.5 text-cyan-400" />}
              onClick={() => void handleLoadSample()}
            >
              Cargar dataset de demostración
            </Button>
          </div>

          <label
            htmlFor="dataset-file-input"
            className="flex cursor-pointer flex-col items-center justify-center rounded-xl border-2 border-dashed border-strong bg-surface/60 px-6 py-8 text-center transition-colors hover:border-emerald-500/60 hover:bg-elevated/40"
          >
            <FileSpreadsheet className="mb-2 h-9 w-9 text-emerald-400" />
            <p className="text-sm font-medium text-slate-200">
              {selectedFile
                ? `Archivo seleccionado: ${selectedFile.name}`
                : "Haz clic para seleccionar tu archivo CSV o Excel"}
            </p>
            <p className="mt-1 text-xs text-slate-400">
              Columnas recomendadas: timestamp, kwh_consumo, zona_circuito, temperatura_c, tarifa_usd_kwh
            </p>
            <input
              id="dataset-file-input"
              type="file"
              accept=".csv,.xlsx,.xls"
              onChange={handleFileChange}
              className="sr-only"
            />
          </label>

          <div className="grid gap-3 sm:grid-cols-[1fr_auto]">
            <input
              type="text"
              value={customName}
              onChange={(e) => setCustomName(e.target.value)}
              placeholder="Nombre descriptivo del dataset (ej. Sede Norte Marzo)"
              className="dv-input"
            />
            <Button type="submit" variant="primary" isLoading={uploading} disabled={!selectedFile}>
              Subir y validar archivo
            </Button>
          </div>
        </form>

        <form onSubmit={(e) => void handleSyncExternal(e)} className="dv-panel space-y-4 p-5">
          <h2 className="flex items-center gap-2 text-base font-semibold text-slate-100">
            <CloudSun className="h-5 w-5 text-cyan-400" />
            Enriquecimiento Externo (API)
          </h2>
          <p className="text-xs leading-relaxed text-slate-400">
            Consulta Open-Meteo por coordenadas geográficas para rellenar temperatura exterior e
            imputar franjas tarifarias horarias sobre el dataset activo.
          </p>

          <div className="grid grid-cols-2 gap-3">
            <div>
              <label htmlFor="lat-input" className="mb-1 block text-xs text-slate-300">
                Latitud
              </label>
              <input
                id="lat-input"
                type="text"
                value={latitude}
                onChange={(e) => setLatitude(e.target.value)}
                className="dv-input font-mono text-xs"
              />
            </div>
            <div>
              <label htmlFor="lon-input" className="mb-1 block text-xs text-slate-300">
                Longitud
              </label>
              <input
                id="lon-input"
                type="text"
                value={longitude}
                onChange={(e) => setLongitude(e.target.value)}
                className="dv-input font-mono text-xs"
              />
            </div>
          </div>

          <Button
            type="submit"
            variant="secondary"
            isLoading={syncingExternal}
            disabled={!activeDatasetId}
            className="w-full"
          >
            Sincronizar Clima y Tarifas
          </Button>
        </form>
      </section>

      <section className="dv-panel space-y-4 p-5">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h2 className="text-base font-semibold text-slate-100">Datasets Disponibles</h2>
            <p className="text-xs text-slate-400">
              Selecciona un conjunto de datos para inspeccionar su estructura o pasar a limpieza.
            </p>
          </div>
          {activeDataset && (
            <Button
              variant="primary"
              size="sm"
              icon={<ArrowRight className="h-4 w-4" />}
              onClick={() => navigate("/processing")}
            >
              Ir a Procesamiento y Limpieza
            </Button>
          )}
        </div>

        {datasets.length === 0 ? (
          <p className="text-sm text-slate-400">
            No has cargado ningún dataset todavía. Usa el botón de demostración o sube un archivo.
          </p>
        ) : (
          <div className="grid gap-3 md:grid-cols-2 xl:grid-cols-3">
            {datasets.map((ds) => {
              const isSelected = ds.id === activeDatasetId;
              return (
                <div
                  key={ds.id}
                  className={`flex flex-col justify-between rounded-xl border p-4 transition-colors ${
                    isSelected
                      ? "border-emerald-500/60 bg-emerald-500/10"
                      : "border-subtle bg-surface/70 hover:border-strong"
                  }`}
                >
                  <div>
                    <div className="flex items-start justify-between gap-2">
                      <button
                        type="button"
                        onClick={() => setActiveDatasetId(ds.id)}
                        className="text-left text-sm font-semibold text-slate-100 hover:text-emerald-300"
                      >
                        {ds.name}
                      </button>
                      <Badge variant={ds.status === "analyzed" ? "emerald" : "cyan"}>
                        {ds.status}
                      </Badge>
                    </div>
                    <p className="mt-1 font-mono text-xs text-slate-400">
                      {ds.row_count} filas · {ds.column_count} cols · {ds.completeness_pct.toFixed(1)}%
                      completo
                    </p>
                  </div>

                  <div className="mt-3 flex items-center justify-between border-t border-subtle/60 pt-2.5">
                    <button
                      type="button"
                      onClick={() => setActiveDatasetId(ds.id)}
                      className="text-xs font-medium text-cyan-400 hover:underline"
                    >
                      {isSelected ? "Activo actualmente" : "Activar dataset"}
                    </button>
                    <button
                      type="button"
                      onClick={() => void handleDeleteDataset(ds.id)}
                      aria-label={`Eliminar ${ds.name}`}
                      className="rounded p-1 text-slate-400 hover:bg-danger/20 hover:text-red-300"
                    >
                      <Trash2 className="h-3.5 w-3.5" />
                    </button>
                  </div>
                </div>
              );
            })}
          </div>
        )}
      </section>

      {activeDataset && (
        <section className="dv-panel space-y-4 p-5">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div>
              <h2 className="text-base font-semibold text-slate-100">
                Vista Previa de Registros ({activeDataset.name})
              </h2>
              <p className="text-xs text-slate-400">
                Mostrando primeras {preview?.rows.length ?? 0} de {preview?.total_rows ?? 0} filas
                ({preview?.version_used === "processed" ? "versión procesada" : "versión cruda"}).
              </p>
            </div>
            {schemaSummary?.canonical_columns_matched && (
              <div className="flex flex-wrap gap-1.5">
                {schemaSummary.canonical_columns_matched.map((col) => (
                  <Badge key={col} variant="emerald">
                    {col}
                  </Badge>
                ))}
              </div>
            )}
          </div>

          {loadingPreview ? (
            <Spinner label="Cargando muestra tabular..." />
          ) : preview && preview.rows.length > 0 ? (
            <div className="overflow-x-auto rounded-xl border border-subtle bg-surface/60">
              <table className="min-w-full divide-y divide-subtle text-left text-xs">
                <thead className="bg-elevated/80 font-semibold uppercase tracking-wider text-slate-400">
                  <tr>
                    {preview.columns.map((col) => (
                      <th key={col} className="whitespace-nowrap px-3.5 py-2.5">
                        {col}
                      </th>
                    ))}
                  </tr>
                </thead>
                <tbody className="divide-y divide-subtle/60">
                  {preview.rows.map((row, idx) => (
                    <tr key={idx} className="hover:bg-elevated/40">
                      {preview.columns.map((col) => {
                        const cellVal = row[col];
                        return (
                          <td
                            key={col}
                            className="whitespace-nowrap px-3.5 py-2 font-mono text-slate-200"
                          >
                            {cellVal === null || cellVal === undefined ? (
                              <span className="text-amber-400">NULL</span>
                            ) : (
                              String(cellVal)
                            )}
                          </td>
                        );
                      })}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          ) : (
            <p className="text-sm text-slate-400">Sin filas para previsualizar.</p>
          )}
        </section>
      )}
    </DashboardLayout>
  );
}
