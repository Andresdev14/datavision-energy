import {
  Bot,
  FileText,
  Filter,
  LayoutDashboard,
  LineChart,
  LogOut,
  SlidersHorizontal,
  UploadCloud,
  X,
} from "lucide-react";
import type { ReactNode } from "react";
import { NavLink } from "react-router-dom";
import logoUrl from "../../assets/logo.svg";
import { useAppContext } from "../../hooks/useAppContext";

interface NavItem {
  to: string;
  label: string;
  icon: ReactNode;
  accentAi?: boolean;
}

const NAV_ITEMS: NavItem[] = [
  { to: "/dashboard", label: "Dashboard principal", icon: <LayoutDashboard className="h-4 w-4" /> },
  { to: "/import", label: "Importación de datos", icon: <UploadCloud className="h-4 w-4" /> },
  { to: "/processing", label: "Procesamiento y limpieza", icon: <Filter className="h-4 w-4" /> },
  { to: "/analytics", label: "Análisis y predicciones", icon: <LineChart className="h-4 w-4" /> },
  {
    to: "/simulator",
    label: "Simulador ROI y Comparador",
    icon: <SlidersHorizontal className="h-4 w-4" />,
  },
  { to: "/ai", label: "DataVision AI", icon: <Bot className="h-4 w-4" />, accentAi: true },
  { to: "/reports", label: "Informes e historial", icon: <FileText className="h-4 w-4" /> },
];

interface SidebarProps {
  mobileOpen: boolean;
  onCloseMobile: () => void;
}

export function Sidebar({ mobileOpen, onCloseMobile }: SidebarProps) {
  const { user, logout } = useAppContext();

  const content = (
    <div className="flex h-full w-60 flex-col border-r border-subtle bg-surface">
      <div className="flex items-center justify-between border-b border-subtle px-4 py-4">
        <div className="flex items-center gap-3">
          <img src={logoUrl} alt="DataVision Energy" className="h-9 w-9" />
          <div>
            <p className="text-sm font-bold tracking-tight text-slate-100">DataVision</p>
            <p className="text-[11px] font-medium uppercase tracking-widest text-emerald-400">
              Energy
            </p>
          </div>
        </div>
        <button
          type="button"
          onClick={onCloseMobile}
          aria-label="Cerrar menú"
          className="rounded-lg p-1 text-slate-400 hover:bg-elevated hover:text-slate-200 lg:hidden"
        >
          <X className="h-5 w-5" />
        </button>
      </div>

      <nav className="flex-1 space-y-1 overflow-y-auto px-3 py-4" aria-label="Navegación principal">
        {NAV_ITEMS.map((item) => (
          <NavLink
            key={item.to}
            to={item.to}
            onClick={onCloseMobile}
            className={({ isActive }) =>
              `flex items-center gap-3 rounded-lg px-3 py-2.5 text-sm font-medium transition-colors ${
                isActive
                  ? item.accentAi
                    ? "border border-violet-500/40 bg-violet-500/15 text-violet-200"
                    : "border border-emerald-500/35 bg-emerald-500/15 text-emerald-300"
                  : "text-slate-300 hover:bg-elevated hover:text-slate-100"
              }`
            }
          >
            {item.icon}
            <span className="truncate">{item.label}</span>
          </NavLink>
        ))}
      </nav>

      <div className="border-t border-subtle p-4">
        {user && (
          <div className="mb-3 rounded-lg border border-subtle bg-card/70 px-3 py-2.5">
            <p className="truncate text-xs font-semibold text-slate-100">{user.full_name}</p>
            <p className="truncate text-[11px] text-slate-400">{user.role}</p>
          </div>
        )}
        <button
          type="button"
          onClick={logout}
          className="flex w-full items-center justify-center gap-2 rounded-lg border border-strong bg-elevated/80 px-3 py-2 text-xs font-medium text-slate-300 transition-colors hover:border-danger/50 hover:text-red-300"
        >
          <LogOut className="h-3.5 w-3.5" />
          Cerrar sesión
        </button>
      </div>
    </div>
  );

  return (
    <>
      <aside className="hidden shrink-0 lg:block">{content}</aside>
      {mobileOpen && (
        <div className="fixed inset-0 z-50 flex lg:hidden">
          <div
            className="fixed inset-0 bg-black/70 backdrop-blur-sm"
            onClick={onCloseMobile}
            aria-hidden="true"
          />
          <aside className="relative z-10 h-full">{content}</aside>
        </div>
      )}
    </>
  );
}
