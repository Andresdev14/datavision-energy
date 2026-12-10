import { Database, Sparkles, UploadCloud } from "lucide-react";
import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { useAppContext } from "../../hooks/useAppContext";
import { datasetService } from "../../services/datasetService";
import { Button } from "./Button";

interface EmptyDatasetStateProps {
  title?: string;
  description?: string;
  onSampleLoaded?: (datasetId: number) => void;
}

export function EmptyDatasetState({
  title = "Aún no hay un dataset energético activo",
  description = "Importa un archivo CSV/Excel con lecturas horarias o carga el dataset industrial de demostración (Planta Norte · 30 días) para habilitar analítica, ML y DataVision AI.",
  onSampleLoaded,
}: EmptyDatasetStateProps) {
  const navigate = useNavigate();
  const { refreshDatasets } = useAppContext();
  const [loadingSample, setLoadingSample] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  async function handleLoadSample() {
    setLoadingSample(true);
    setErrorMsg(null);
    try {
      const res = await datasetService.loadSample();
      await refreshDatasets(res.dataset.id);
      if (onSampleLoaded) {
        onSampleLoaded(res.dataset.id);
      }
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "No se pudo cargar el dataset de muestra.");
    } finally {
      setLoadingSample(false);
    }
  }

  return (
    <div className="dv-panel mx-auto flex max-w-2xl flex-col items-center px-6 py-12 text-center">
      <div className="mb-4 flex h-14 w-14 items-center justify-center rounded-2xl border border-emerald-500/30 bg-emerald-500/10 text-emerald-400">
        <Database className="h-7 w-7" />
      </div>
      <h2 className="text-lg font-semibold text-slate-100">{title}</h2>
      <p className="mt-2 max-w-lg text-sm leading-relaxed text-slate-400">{description}</p>

      {errorMsg && (
        <p className="mt-3 rounded-lg border border-danger/30 bg-danger/10 px-3 py-2 text-xs text-red-300">
          {errorMsg}
        </p>
      )}

      <div className="mt-6 flex flex-wrap items-center justify-center gap-3">
        <Button
          variant="primary"
          isLoading={loadingSample}
          icon={<Sparkles className="h-4 w-4" />}
          onClick={() => void handleLoadSample()}
        >
          Cargar dataset de demostración
        </Button>
        <Button
          variant="secondary"
          icon={<UploadCloud className="h-4 w-4" />}
          onClick={() => navigate("/import")}
        >
          Ir a Importación de datos
        </Button>
      </div>
    </div>
  );
}
