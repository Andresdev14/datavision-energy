import type { ReactNode } from "react";

type KpiAccent = "emerald" | "cyan" | "violet" | "amber" | "danger";

interface KpiCardProps {
  title: string;
  value: string;
  subtitle?: string;
  delta?: string;
  deltaTone?: "positive" | "negative" | "neutral";
  accent?: KpiAccent;
  icon: ReactNode;
}

const ACCENT_STYLES: Record<KpiAccent, { border: string; iconBg: string }> = {
  emerald: {
    border: "border-t-emerald-500",
    iconBg: "bg-emerald-500/15 text-emerald-400",
  },
  cyan: {
    border: "border-t-cyan-500",
    iconBg: "bg-cyan-500/15 text-cyan-400",
  },
  violet: {
    border: "border-t-violet-500",
    iconBg: "bg-violet-500/15 text-violet-400",
  },
  amber: {
    border: "border-t-amber-500",
    iconBg: "bg-amber-500/15 text-amber-400",
  },
  danger: {
    border: "border-t-danger",
    iconBg: "bg-danger/15 text-red-400",
  },
};

const DELTA_CLASSES: Record<"positive" | "negative" | "neutral", string> = {
  positive: "text-emerald-400",
  negative: "text-red-400",
  neutral: "text-slate-400",
};

export function KpiCard({
  title,
  value,
  subtitle,
  delta,
  deltaTone = "neutral",
  accent = "emerald",
  icon,
}: KpiCardProps) {
  const styles = ACCENT_STYLES[accent];
  return (
    <article className={`dv-panel border-t-2 p-5 ${styles.border}`}>
      <div className="flex items-start justify-between gap-3">
        <div className="min-w-0">
          <p className="text-xs font-medium uppercase tracking-wider text-slate-400">{title}</p>
          <p className="mt-2 truncate font-mono text-2xl font-bold tracking-tight text-slate-50">
            {value}
          </p>
        </div>
        <div
          className={`flex h-10 w-10 shrink-0 items-center justify-center rounded-xl ${styles.iconBg}`}
          aria-hidden="true"
        >
          {icon}
        </div>
      </div>

      {(subtitle || delta) && (
        <div className="mt-3 flex items-center justify-between gap-2 text-xs">
          {subtitle ? <span className="truncate text-slate-400">{subtitle}</span> : <span />}
          {delta && <span className={`shrink-0 font-medium ${DELTA_CLASSES[deltaTone]}`}>{delta}</span>}
        </div>
      )}
    </article>
  );
}
