import { Loader2 } from "lucide-react";

interface SpinnerProps {
  label?: string;
  fullHeight?: boolean;
}

export function Spinner({ label = "Cargando información energética...", fullHeight = false }: SpinnerProps) {
  return (
    <div
      className={`flex flex-col items-center justify-center gap-3 text-slate-400 ${
        fullHeight ? "min-h-[320px]" : "py-10"
      }`}
      role="status"
      aria-live="polite"
    >
      <Loader2 className="h-7 w-7 animate-spin text-emerald-400" aria-hidden="true" />
      <p className="text-sm">{label}</p>
    </div>
  );
}
