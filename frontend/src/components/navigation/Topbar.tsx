import { Database, Menu } from "lucide-react";
import { useAppContext } from "../../hooks/useAppContext";
import { Badge } from "../common/Badge";

interface TopbarProps {
  title: string;
  subtitle?: string;
  onOpenMobileMenu: () => void;
}

export function Topbar({ title, subtitle, onOpenMobileMenu }: TopbarProps) {
  const { datasets, activeDataset, activeDatasetId, setActiveDatasetId } = useAppContext();

  const statusVariant =
    activeDataset?.status === "analyzed"
      ? "emerald"
      : activeDataset?.status === "cleaned"
        ? "cyan"
        : "amber";

  return (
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
  );
}
