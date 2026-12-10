import { useEffect, useMemo, useState } from "react";
import { useNavigate } from "react-router-dom";
import { Command, Database, Menu, Search, Sparkles, X } from "lucide-react";
import { useAppContext } from "../../hooks/useAppContext";
import { datasetService } from "../../services/datasetService";
import { Badge } from "../common/Badge";

interface TopbarProps {
  title: string;
  subtitle?: string;
  onOpenMobileMenu: () => void;
}

interface QuickActionItem {
  id: string;
  label: string;
  category: string;
  path?: string;
  actionType?: "load-benchmark";
}

const STATIC_ACTIONS: QuickActionItem[] = [
  { id: "nav-dashboard", label: "Ir a Dashboard Principal", category: "Navegación", path: "/dashboard" },
  { id: "nav-import", label: "Ir a Importación de Datos (CSV / Excel / Open-Meteo)", category: "Navegación", path: "/import" },
  { id: "nav-processing", label: "Ir a Procesamiento y Limpieza Pandas", category: "Navegación", path: "/processing" },
  { id: "nav-analytics", label: "Ir a Análisis Visual, Heatmap y Anomalías", category: "Navegación", path: "/analytics" },
  { id: "nav-simulator", label: "Abrir Simulador What-If, Solar PV y Comparador", category: "Optimización", path: "/simulator" },
  { id: "nav-ai", label: "Consultar a DataVision AI en lenguaje natural", category: "Inteligencia Artificial", path: "/ai" },
  { id: "nav-reports", label: "Generar o descargar Informes (PDF / Excel / CSV)", category: "Reportes", path: "/reports" },
  {
    id: "act-benchmark",
    label: "Cargar 2ª Sede Demo (Sede Logística Sur) y abrir Comparador",
    category: "Acción Rápida",
    actionType: "load-benchmark",
  },
];

export function Topbar({ title, subtitle, onOpenMobileMenu }: TopbarProps) {
  const navigate = useNavigate();
  const { datasets, activeDataset, activeDatasetId, setActiveDatasetId, refreshDatasets } =
    useAppContext();

  const [paletteOpen, setPaletteOpen] = useState(false);
  const [query, setQuery] = useState("");
  const [runningAction, setRunningAction] = useState(false);

  useEffect(() => {
    function handleKeyDown(e: KeyboardEvent) {
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k") {
        e.preventDefault();
        setPaletteOpen((prev) => !prev);
      } else if (e.key === "Escape") {
        setPaletteOpen(false);
      }
    }
    window.addEventListener("keydown", handleKeyDown);
    return () => window.removeEventListener("keydown", handleKeyDown);
  }, []);

  const filteredActions = useMemo(() => {
    const q = query.trim().toLowerCase();
    if (!q) return STATIC_ACTIONS;
    return STATIC_ACTIONS.filter(
      (item) =>
        item.label.toLowerCase().includes(q) || item.category.toLowerCase().includes(q)
    );
  }, [query]);

  async function executeQuickAction(item: QuickActionItem) {
    if (item.path) {
      setPaletteOpen(false);
      setQuery("");
      navigate(item.path);
      return;
    }
    if (item.actionType === "load-benchmark") {
      setRunningAction(true);
      try {
        const res = await datasetService.loadBenchmark();
        await refreshDatasets(activeDatasetId ?? res.dataset.id);
        setPaletteOpen(false);
        setQuery("");
        navigate("/simulator");
      } finally {
        setRunningAction(false);
      }
    }
  }

  const statusVariant =
    activeDataset?.status === "analyzed"
      ? "emerald"
      : activeDataset?.status === "cleaned"
        ? "cyan"
        : "amber";

  return (
    <>
      <header className="sticky top-0 z-30 flex flex-wrap items-center justify-between gap-3 border-b border-subtle bg-surface/90 px-4 py-3.5 backdrop-blur-md sm:px-6">
        <div className="flex items-center gap-3">
          <button
            type="button"
            onClick={onOpenMobileMenu}
            aria-label="Abrir menú lateral"
            className="rounded-lg border border-strong bg-elevated p-2 text-slate-200 hover:bg-slate-700 lg:hidden"
          >
            <Menu className="h-5 w-5" />
          </button>
          <div>
            <h1 className="text-base font-semibold text-slate-100 sm:text-lg">{title}</h1>
            {subtitle && <p className="text-xs text-slate-400">{subtitle}</p>}
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-2.5">
          <button
            type="button"
            onClick={() => setPaletteOpen(true)}
            className="flex items-center gap-2 rounded-lg border border-strong bg-card px-3 py-1.5 text-xs text-slate-300 transition-colors hover:border-cyan-500/50 hover:text-slate-100"
          >
            <Command className="h-3.5 w-3.5 text-cyan-400" />
            <span className="hidden sm:inline">Acciones rápidas</span>
            <kbd className="rounded bg-elevated px-1.5 py-0.5 font-mono text-[10px] text-slate-400">
              Ctrl+K
            </kbd>
          </button>

          {datasets.length > 0 && (
            <div className="flex items-center gap-2 rounded-lg border border-strong bg-card px-3 py-1.5">
              <Database className="h-3.5 w-3.5 text-emerald-400" aria-hidden="true" />
              <label htmlFor="active-dataset-select" className="sr-only">
                Dataset activo
              </label>
              <select
                id="active-dataset-select"
                value={activeDatasetId ?? ""}
                onChange={(e) => {
                  const val = Number(e.target.value);
                  setActiveDatasetId(Number.isFinite(val) && val > 0 ? val : null);
                }}
                className="max-w-[210px] bg-transparent text-xs font-medium text-slate-100 focus:outline-none"
              >
                {datasets.map((ds) => (
                  <option key={ds.id} value={ds.id} className="bg-surface text-slate-100">
                    {ds.name} ({ds.row_count} filas)
                  </option>
                ))}
              </select>
            </div>
          )}

          {activeDataset && (
            <Badge variant={statusVariant}>
              {activeDataset.status.toUpperCase()} · {activeDataset.completeness_pct.toFixed(1)}%
            </Badge>
          )}
        </div>
      </header>

      {paletteOpen && (
        <div
          className="fixed inset-0 z-50 flex items-start justify-center bg-black/70 px-4 pt-20 backdrop-blur-sm"
          role="dialog"
          aria-modal="true"
          aria-label="Paleta de acciones rápidas"
        >
          <div className="dv-panel w-full max-w-lg overflow-hidden border-strong bg-surface shadow-2xl">
            <div className="flex items-center gap-2 border-b border-subtle px-4 py-3">
              <Search className="h-4 w-4 text-slate-400" />
              <input
                type="text"
                autoFocus
                value={query}
                onChange={(e) => setQuery(e.target.value)}
                placeholder="Buscar pantalla o acción (ej. Simulador, IA, PDF)..."
                className="w-full bg-transparent text-sm text-slate-100 placeholder-slate-400 focus:outline-none"
              />
              <button
                type="button"
                onClick={() => setPaletteOpen(false)}
                aria-label="Cerrar paleta"
                className="rounded p-1 text-slate-400 hover:bg-elevated hover:text-slate-100"
              >
                <X className="h-4 w-4" />
              </button>
            </div>

            <div className="max-h-80 divide-y divide-subtle/60 overflow-y-auto p-2">
              {filteredActions.length === 0 ? (
                <p className="px-3 py-6 text-center text-xs text-slate-400">
                  No se encontraron acciones para "{query}".
                </p>
              ) : (
                filteredActions.map((item) => (
                  <button
                    key={item.id}
                    type="button"
                    disabled={runningAction}
                    onClick={() => void executeQuickAction(item)}
                    className="flex w-full items-center justify-between gap-2 rounded-lg px-3 py-2.5 text-left text-xs text-slate-200 transition-colors hover:bg-elevated"
                  >
                    <span className="flex items-center gap-2 font-medium">
                      <Sparkles className="h-3.5 w-3.5 text-emerald-400" />
                      {item.label}
                    </span>
                    <Badge variant="neutral">{item.category}</Badge>
                  </button>
                ))
              )}
            </div>
          </div>
        </div>
      )}
    </>
  );
}
