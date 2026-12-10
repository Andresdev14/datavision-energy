import { Line } from "react-chartjs-2";
import type { ChartData, ChartOptions } from "chart.js";
import type { HourlySimulationPoint } from "../../interfaces";
import "./chartSetup";

interface SimulationCurveChartProps {
  points: HourlySimulationPoint[];
}

export function SimulationCurveChart({ points }: SimulationCurveChartProps) {
  const labels = points.map((p) => p.hour_label);

  const data: ChartData<"line"> = {
    labels,
    datasets: [
      {
        label: "Demanda Base (kWh/h)",
        data: points.map((p) => p.baseline_kwh),
        borderColor: "#94A3B8",
        backgroundColor: "rgba(148, 163, 184, 0.08)",
        borderDash: [5, 4],
        tension: 0.35,
        pointRadius: 2,
        borderWidth: 2,
      },
      {
        label: "Demanda Optimizada (kWh/h)",
        data: points.map((p) => p.optimized_kwh),
        borderColor: "#10B981",
        backgroundColor: "rgba(16, 185, 129, 0.2)",
        fill: true,
        tension: 0.35,
        pointRadius: 2.5,
        borderWidth: 2.4,
      },
      {
        label: "Aporte Solar PV (kWh/h)",
        data: points.map((p) => p.solar_offset_kwh),
        borderColor: "#F59E0B",
        backgroundColor: "rgba(245, 158, 11, 0.14)",
        fill: true,
        tension: 0.35,
        pointRadius: 2,
        borderWidth: 1.8,
      },
    ],
  };

  const options: ChartOptions<"line"> = {
    responsive: true,
    maintainAspectRatio: false,
    interaction: { mode: "index", intersect: false },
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
        grid: { color: "rgba(51, 65, 85, 0.25)" },
        ticks: { color: "#94A3B8", maxTicksLimit: 12 },
      },
      y: {
        grid: { color: "rgba(51, 65, 85, 0.35)" },
        ticks: { color: "#94A3B8" },
      },
    },
  };

  return (
    <div className="h-72">
      <Line data={data} options={options} />
    </div>
  );
}
