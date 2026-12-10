import { Doughnut } from "react-chartjs-2";
import type { ChartData, ChartOptions } from "chart.js";
import type { ZoneBreakdownItem } from "../../interfaces";
import "./chartSetup";

interface ZoneDonutChartProps {
  zones: ZoneBreakdownItem[];
}

const PALETTE = ["#10B981", "#06B6D4", "#8B5CF6", "#F59E0B", "#EC4899", "#64748B"];

export function ZoneDonutChart({ zones }: ZoneDonutChartProps) {
  const data: ChartData<"doughnut"> = {
    labels: zones.map((z) => z.zona_circuito),
    datasets: [
      {
        data: zones.map((z) => z.kwh_consumo),
        backgroundColor: zones.map((_, i) => PALETTE[i % PALETTE.length] ?? "#10B981"),
        borderColor: "#162032",
        borderWidth: 2,
      },
    ],
  };

  const options: ChartOptions<"doughnut"> = {
    responsive: true,
    maintainAspectRatio: false,
    cutout: "66%",
    plugins: {
      legend: {
        position: "bottom",
        labels: { color: "#CBD5E1", boxWidth: 12, padding: 14 },
      },
      tooltip: {
        backgroundColor: "#0F172A",
        borderColor: "#334155",
        borderWidth: 1,
      },
    },
  };

  return (
    <div className="h-64">
      <Doughnut data={data} options={options} />
    </div>
  );
}
