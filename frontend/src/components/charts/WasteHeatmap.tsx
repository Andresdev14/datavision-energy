import type { HeatmapPayload } from "../../interfaces";

interface WasteHeatmapProps {
  heatmap: HeatmapPayload;
}

function getHeatCellColor(value: number, maxVal: number): string {
  if (maxVal <= 0) return "bg-surface text-slate-400";
  const ratio = value / maxVal;
  if (ratio >= 0.85) return "bg-danger/75 text-white border-danger/50";
  if (ratio >= 0.65) return "bg-amber-500/65 text-slate-950 font-semibold border-amber-400/50";
  if (ratio >= 0.4) return "bg-cyan-500/40 text-cyan-100 border-cyan-500/30";
  return "bg-emerald-500/25 text-emerald-200 border-emerald-500/20";
}

export function WasteHeatmap({ heatmap }: WasteHeatmapProps) {
  const flatValues = heatmap.matrix_kwh.flat();
  const maxVal = flatValues.length > 0 ? Math.max(...flatValues) : 0;

  return (
    <div className="space-y-3">
      <div className="overflow-x-auto">
        <div className="min-w-[540px]">
          <div className="mb-1.5 grid grid-cols-[90px_repeat(6,minmax(0,1fr))] gap-1.5 text-center text-[11px] font-medium text-slate-400">
            <div className="text-left">Día \ Franja</div>
            {heatmap.time_blocks.map((block) => (
              <div key={block}>{block}</div>
            ))}
          </div>

          <div className="space-y-1.5">
            {heatmap.days.map((day, dIdx) => {
              const row = heatmap.matrix_kwh[dIdx] ?? [];
              return (
                <div
                  key={day}
                  className="grid grid-cols-[90px_repeat(6,minmax(0,1fr))] items-center gap-1.5"
                >
                  <div className="truncate text-xs font-medium text-slate-300">{day}</div>
                  {heatmap.time_blocks.map((block, bIdx) => {
                    const val = row[bIdx] ?? 0;
                    return (
                      <div
                        key={`${day}-${block}`}
                        title={`${day} ${block}: ${val.toFixed(1)} kWh promedio`}
                        className={`rounded-md border px-2 py-2 text-center font-mono text-xs transition-transform hover:scale-[1.03] ${getHeatCellColor(
                          val,
                          maxVal
                        )}`}
                      >
                        {val.toFixed(1)}
                      </div>
                    );
                  })}
                </div>
              );
            })}
          </div>
        </div>
      </div>

      <p className="rounded-lg border border-subtle bg-surface/70 px-3 py-2 text-xs text-slate-300">
        {heatmap.hotspot_summary}
      </p>
    </div>
  );
}
