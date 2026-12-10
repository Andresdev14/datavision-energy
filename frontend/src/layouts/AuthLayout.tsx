import type { ReactNode } from "react";
import { Activity, Cpu, ShieldCheck } from "lucide-react";
import logoUrl from "../assets/logo.svg";

interface AuthLayoutProps {
  children: ReactNode;
}

export function AuthLayout({ children }: AuthLayoutProps) {
  return (
    <div className="grid min-h-screen bg-canvas lg:grid-cols-2">
      <section className="relative hidden flex-col justify-between overflow-hidden border-r border-subtle bg-gradient-to-br from-surface via-canvas to-card p-10 lg:flex">
        <div className="flex items-center gap-3">
          <img src={logoUrl} alt="DataVision Energy" className="h-10 w-10" />
          <div>
            <p className="text-lg font-bold tracking-tight text-slate-100">DataVision Energy</p>
            <p className="text-xs font-medium uppercase tracking-widest text-emerald-400">
              Plataforma Inteligente de Eficiencia Eléctrica
            </p>
          </div>
        </div>

        <div className="max-w-lg space-y-6">
          <h2 className="text-3xl font-bold leading-tight text-slate-50">
            Transforma lecturas eléctricas en{" "}
            <span className="text-emerald-400">ahorro medible</span> y detección temprana de
            anomalías.
          </h2>
          <p className="text-sm leading-relaxed text-slate-300">
            Centraliza datos horarios de submedidores, automatiza la limpieza estadística con
            Pandas/NumPy, detecta consumo fantasma nocturno con Isolation Forest y pronostica picos
            de demanda con Scikit-learn e interpretación IA.
          </p>

          <div className="grid gap-3 pt-2">
            <div className="flex items-start gap-3 rounded-xl border border-subtle bg-card/70 p-4">
              <Activity className="mt-0.5 h-5 w-5 shrink-0 text-emerald-400" />
              <div>
                <p className="text-sm font-semibold text-slate-100">
                  Detección de desperdicio nocturno
                </p>
                <p className="text-xs text-slate-400">
                  Identifica circuitos con carga base anormal fuera de horario laboral.
                </p>
              </div>
            </div>

            <div className="flex items-start gap-3 rounded-xl border border-subtle bg-card/70 p-4">
              <Cpu className="mt-0.5 h-5 w-5 shrink-0 text-cyan-400" />
              <div>
                <p className="text-sm font-semibold text-slate-100">
                  Pronóstico de demanda 7 / 14 / 30 días
                </p>
                <p className="text-xs text-slate-400">
                  Gradient Boosting + correlación térmica climática para evitar penalizaciones.
                </p>
              </div>
            </div>

            <div className="flex items-start gap-3 rounded-xl border border-subtle bg-card/70 p-4">
              <ShieldCheck className="mt-0.5 h-5 w-5 shrink-0 text-violet-400" />
              <div>
                <p className="text-sm font-semibold text-slate-100">
                  Consultas ejecutivas con DataVision AI
                </p>
                <p className="text-xs text-slate-400">
                  Resúmenes automáticos y reportes exportables en PDF, Excel, CSV y JSON.
                </p>
              </div>
            </div>
          </div>
        </div>

        <p className="text-xs text-slate-500">
          DataVision: transforma datos en conocimiento · Arquitectura FastAPI + React + Scikit-learn
        </p>
      </section>

      <main className="flex items-center justify-center p-6 sm:p-10">{children}</main>
    </div>
  );
}
