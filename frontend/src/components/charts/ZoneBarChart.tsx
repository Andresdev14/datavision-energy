import { Bar } from "react-chartjs-2";
import type { ChartData, ChartOptions } from "chart.js";
import type { TariffBreakdownItem, ZoneBreakdownItem } from "../../interfaces";
import "./chartSetup";

interface ZoneBarChartProps {
  zones: ZoneBreakdownItem[];
  tariffs?: TariffBreakdownItem[];
  mode?: "zones" | "tariffs";
}

export function ZoneBarChart({ zones, tariffs = [], mode = "zones" }: ZoneBarChartProps) {
  const labels =
    mode === "zones" ? zones.map((z) => z.zona_circuito) : tariffs.map((t) => t.franja);
  const kwhData =
    mode === "zones" ? zones.map((z) => z.kwh_consumo) : tariffs.map((t) => t.kwh_consumo);
  const costData =
    mode === "zones" ? zones.map((z) => z.costo_usd) : tariffs.map((t) => t.costo_usd);

  const data: ChartData<"bar"> = {
    labels,
    datasets: [
      {
        label: "Consumo (kWh)",
        data: kwhData,
        backgroundColor: "rgba(16, 185, 129, 0.75)",
        borderColor: "#10B981",
        borderWidth: 1,
        borderRadius: 6,
      },
      {
        label: "Costo (USD)",
        data: costData,
        backgroundColor: "rgba(6, 182, 212, 0.75)",
        borderColor: "#06B6D4",
        borderWidth: 1,
        borderRadius: 6,
      },
    ],
  };

  const options: ChartOptions<"bar"> = {
    responsive: true,
    maintainAspectRatio: false,
    plugins: {
      legend: {
        position: "top",
        labels: { color: "#CBD5E1", boxWidth: 12 },
      },
      tooltip: {
        backgroundColor: "#0F172A",
        borderColor: "#334155",
        borderWidth: 1,
      },
    },
    scales: {
      x: {
        grid: { display: false },
        ticks: { color: "#94A3B8" },
      },
      y: {
        grid: { color: "rgba(51, 65, 85, 0.35)" },
        ticks: { color: "#94A3B8" },
      },
    },
  };

  return (
    <div className="h-64">
      <Bar data={data} options={options} />
    </div>
  );
}
