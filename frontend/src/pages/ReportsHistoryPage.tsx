import { useEffect, useState, type FormEvent } from "react";
import { Download, FileCheck2, FilePlus2, FileSpreadsheet, FileText } from "lucide-react";
import { KpiCard } from "../components/cards/KpiCard";
import { Badge } from "../components/common/Badge";
import { Button } from "../components/common/Button";
import { EmptyDatasetState } from "../components/common/EmptyDatasetState";
import { Spinner } from "../components/common/Spinner";
import { DataTable, type TableColumn } from "../components/tables/DataTable";
import { useAppContext } from "../hooks/useAppContext";
import type {
  ReportExportFormat,
  ReportItemResponse,
  ReportListResponse,
} from "../interfaces";
import { DashboardLayout } from "../layouts/DashboardLayout";
import { reportService } from "../services/reportService";

const SECTION_OPTIONS = [
  { id: "kpis", label: "KPIs Energéticos" },
  { id: "zones", label: "Desglose por Zonas" },
  { id: "anomalies", label: "Anomalías Isolation Forest" },
  { id: "forecast", label: "Pronóstico ML 7 días" },
  { id: "ai_recommendations", label: "Recomendaciones IA" },
];

export function ReportsHistoryPage() {
  const { activeDatasetId, activeDataset } = useAppContext();

  const [reports, setReports] = useState<ReportListResponse | null>(null);
  const [title, setTitle] = useState("");
  const [exportFormat, setExportFormat] = useState<ReportExportFormat>("pdf");
  const [sectionsIncluded, setSectionsIncluded] = useState<string[]>([
    "kpis",
    "zones",
    "anomalies",
    "forecast",
    "ai_recommendations",
  ]);
  const [loading, setLoading] = useState(false);
  const [generating, setGenerating] = useState(false);
  const [downloadingId, setDownloadingId] = useState<number | null>(null);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [successMsg, setSuccessMsg] = useState<string | null>(null);

  async function loadReports() {
    setLoading(true);
    setErrorMsg(null);
    try {
      const res = await reportService.list();
      setReports(res);
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "No se pudo cargar el historial de informes.");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    void loadReports();
  }, []);

  function toggleSection(sectionId: string) {
    setSectionsIncluded((prev) =>
      prev.includes(sectionId) ? prev.filter((item) => item !== sectionId) : [...prev, sectionId]
    );
  }

  async function handleGenerate(e: FormEvent) {
    e.preventDefault();
    if (!activeDatasetId) return;
    if (sectionsIncluded.length === 0) {
      setErrorMsg("Selecciona al menos una sección para incluir en el informe.");
      return;
    }
    setGenerating(true);
    setErrorMsg(null);
    setSuccessMsg(null);
    try {
      const created = await reportService.generate(activeDatasetId, {
        title: title.trim() || undefined,
        export_format: exportFormat,
        sections_included: sectionsIncluded,
      });
      setTitle("");
      setSuccessMsg(
        `Informe ${created.report_code} generado en formato ${created.export_format.toUpperCase()}.`
      );
      await loadReports();
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "No se pudo generar el informe.");
    } finally {
      setGenerating(false);
    }
  }

  async function handleDownload(item: ReportItemResponse) {
    setDownloadingId(item.id);
    setErrorMsg(null);
    try {
      await reportService.download(
        item.id,
        `${item.report_code}.${item.export_format.toLowerCase()}`
      );
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Error descargando el archivo.");
    } finally {
      setDownloadingId(null);
    }
  }

  const columns: TableColumn<ReportItemResponse>[] = [
    {
      key: "code",
      header: "Código",
      render: (r) => <span className="font-mono text-xs text-cyan-300">{r.report_code}</span>,
    },
    {
      key: "title",
      header: "Informe",
      render: (r) => (
        <div>
          <p className="font-medium text-slate-100">{r.title}</p>
          <p className="text-[11px] text-slate-400">{r.dataset_name}</p>
        </div>
      ),
    },
    {
      key: "format",
      header: "Formato",
      render: (r) => <Badge variant="emerald">{r.export_format.toUpperCase()}</Badge>,
    },
    {
      key: "date",
      header: "Fecha",
      render: (r) => (
        <span className="font-mono text-xs text-slate-300">
          {r.created_at.slice(0, 16).replace("T", " ")}
        </span>
      ),
    },
    {
      key: "actions",
      header: "Exportar",
      align: "right",
      render: (r) => (
        <Button
          variant="secondary"
          size="sm"
          isLoading={downloadingId === r.id}
          icon={<Download className="h-3.5 w-3.5" />}
          onClick={() => void handleDownload(r)}
        >
          Descargar
        </Button>
      ),
    },
  ];

  return (
    <DashboardLayout
      title="Informes Ejecutivos e Historial"
      subtitle="Genera reportes auditables y exporta resultados reales en PDF, Excel, CSV o JSON"
    >
      {errorMsg && (
        <div className="rounded-xl border border-danger/40 bg-danger/10 px-4 py-3 text-sm text-red-300">
          {errorMsg}
        </div>
      )}
      {successMsg && (
        <div className="rounded-xl border border-emerald-500/40 bg-emerald-500/10 px-4 py-3 text-sm text-emerald-300">
          {successMsg}
        </div>
      )}

      {reports && (
        <section className="grid gap-4 sm:grid-cols-3">
          <KpiCard
            title="Informes Generados"
            value={String(reports.total_reports)}
            subtitle="Historial persistido en base de datos"
            accent="emerald"
            icon={<FileCheck2 className="h-5 w-5" />}
          />
          <KpiCard
            title="Ahorro Documentado"
            value={`$${reports.documented_savings_usd.toFixed(2)}`}
            subtitle="Oportunidades detectadas en reportes"
            accent="cyan"
            icon={<FileSpreadsheet className="h-5 w-5" />}
          />
          <KpiCard
            title="Última Exportación"
            value={reports.last_export_format ? reports.last_export_format.toUpperCase() : "N/A"}
            subtitle={
              reports.last_export_at
                ? reports.last_export_at.slice(0, 16).replace("T", " ")
                : "Sin exportaciones recientes"
            }
            accent="violet"
            icon={<FileText className="h-5 w-5" />}
          />
        </section>
      )}

      {!activeDataset ? (
        <EmptyDatasetState />
      ) : (
        <section className="grid gap-6 lg:grid-cols-3">
          <form onSubmit={(e) => void handleGenerate(e)} className="dv-panel space-y-4 p-5">
            <h2 className="flex items-center gap-2 text-base font-semibold text-slate-100">
              <FilePlus2 className="h-4 w-4 text-emerald-400" />
              Nuevo Informe Exportable
            </h2>
            <p className="text-xs text-slate-400">
              Dataset origen: <span className="font-medium text-slate-200">{activeDataset.name}</span>
            </p>

            <div>
              <label htmlFor="report-title" className="mb-1 block text-xs text-slate-300">
                Título del informe (opcional)
              </label>
              <input
                id="report-title"
                type="text"
                value={title}
                onChange={(e) => setTitle(e.target.value)}
                placeholder={`Auditoría Energética · ${activeDataset.name}`}
                className="dv-input text-xs"
              />
            </div>

            <div>
              <span className="mb-1.5 block text-xs text-slate-300">Formato de archivo</span>
              <div className="grid grid-cols-4 gap-2 text-xs">
                {(["pdf", "xlsx", "csv", "json"] as ReportExportFormat[]).map((fmt) => (
                  <button
                    key={fmt}
                    type="button"
                    onClick={() => setExportFormat(fmt)}
                    className={`rounded-lg border py-2 font-mono uppercase transition-colors ${
                      exportFormat === fmt
                        ? "border-emerald-500 bg-emerald-500/20 text-emerald-300 font-semibold"
                        : "border-strong bg-surface text-slate-300 hover:border-slate-500"
                    }`}
                  >
                    {fmt}
                  </button>
                ))}
              </div>
            </div>

            <div className="space-y-2">
              <span className="block text-xs text-slate-300">Secciones incluidas</span>
              {SECTION_OPTIONS.map((sec) => (
                <label
                  key={sec.id}
                  className="flex items-center justify-between rounded-lg border border-subtle bg-surface/70 px-3 py-2 text-xs"
                >
                  <span>{sec.label}</span>
                  <input
                    type="checkbox"
                    checked={sectionsIncluded.includes(sec.id)}
                    onChange={() => toggleSection(sec.id)}
                    className="h-4 w-4 accent-emerald-500"
                  />
                </label>
              ))}
            </div>

            <Button type="submit" variant="primary" size="lg" isLoading={generating} className="w-full">
              Generar y guardar informe
            </Button>
          </form>

          <div className="dv-panel space-y-4 p-5 lg:col-span-2">
            <h2 className="text-base font-semibold text-slate-100">Historial de Informes</h2>
            {loading ? (
              <Spinner label="Cargando historial de exportaciones..." />
            ) : (
              <DataTable
                columns={columns}
                rows={reports?.items ?? []}
                rowKey={(r) => r.id}
                emptyMessage="Aún no has generado ningún informe. Crea el primero desde el panel izquierdo."
              />
            )}
          </div>
        </section>
      )}
    </DashboardLayout>
  );
}
