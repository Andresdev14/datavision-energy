import { Line } from "react-chartjs-2";
import type { ChartData, ChartOptions } from "chart.js";
import type { ForecastPoint, TrendSeriesPoint } from "../../interfaces";
import "./chartSetup";

interface LoadForecastChartProps {
  trendSeries: TrendSeriesPoint[];
  forecastPoints: ForecastPoint[];
  showForecast?: boolean;
  heightClass?: string;
}

export function LoadForecastChart({
  trendSeries,
  forecastPoints,
  showForecast = true,
  heightClass = "h-72",
}: LoadForecastChartProps) {
  const historicalLabels = trendSeries.map((pt) => pt.date);
  const futureLabels = showForecast ? forecastPoints.map((pt) => pt.timestamp.slice(0, 10)) : [];
  const allLabels = [...historicalLabels, ...futureLabels];

  const historicalValues: Array<number | null> = [
    ...trendSeries.map((pt) => pt.kwh_consumo),
    ...futureLabels.map(() => null),
  ];

  const lastHistorical =
    trendSeries.length > 0 ? (trendSeries[trendSeries.length - 1]?.kwh_consumo ?? null) : null;

  const forecastValues: Array<number | null> = showForecast
    ? [
        ...historicalLabels.map((_, idx) =>
          idx === historicalLabels.length - 1 ? lastHistorical : null
        ),
        ...forecastPoints.map((pt) => pt.predicted_kwh),
      ]
    : [];

  const lowerValues: Array<number | null> = showForecast
    ? [
        ...historicalLabels.map((_, idx) =>
          idx === historicalLabels.length - 1 ? lastHistorical : null
        ),
        ...forecastPoints.map((pt) => pt.lower_kwh),
      ]
    : [];

  const upperValues: Array<number | null> = showForecast
    ? [
        ...historicalLabels.map((_, idx) =>
          idx === historicalLabels.length - 1 ? lastHistorical : null
        ),
        ...forecastPoints.map((pt) => pt.upper_kwh),
      ]
    : [];

  const data: ChartData<"line"> = {
    labels: allLabels,
    datasets: [
      {
        label: "Consumo Real (kWh)",
        data: historicalValues,
        borderColor: "#10B981",
        backgroundColor: "rgba(16, 185, 129, 0.16)",
        fill: true,
        tension: 0.32,
        pointRadius: 2.5,
        pointHoverRadius: 5,
        borderWidth: 2.2,
      },
      ...(showForecast && forecastPoints.length > 0
        ? [
            {
              label: "Límite Superior IC",
              data: upperValues,
              borderColor: "rgba(6, 182, 212, 0.25)",
              backgroundColor: "rgba(6, 182, 212, 0.08)",
              borderWidth: 1,
              pointRadius: 0,
              fill: "+1",
              tension: 0.3,
            },
            {
              label: "Pronóstico ML (kWh)",
              data: forecastValues,
              borderColor: "#06B6D4",
              backgroundColor: "rgba(6, 182, 212, 0.12)",
              borderDash: [6, 4],
              tension: 0.3,
              pointRadius: 3,
              borderWidth: 2.2,
            },
            {
              label: "Límite Inferior IC",
              data: lowerValues,
              borderColor: "rgba(6, 182, 212, 0.25)",
              borderWidth: 1,
              pointRadius: 0,
              fill: false,
              tension: 0.3,
            },
          ]
        : []),
    ],
  };

  const options: ChartOptions<"line"> = {
    responsive: true,
    maintainAspectRatio: false,
    interaction: { mode: "index", intersect: false },
    plugins: {
      legend: {
        position: "top",
        labels: {
          color: "#CBD5E1",
          boxWidth: 12,
          filter: (item) => !item.text.includes("Límite"),
        },
      },
      tooltip: {
        backgroundColor: "#0F172A",
        borderColor: "#334155",
        borderWidth: 1,
        titleColor: "#F8FAFC",
        bodyColor: "#CBD5E1",
      },
    },
    scales: {
      x: {
        grid: { color: "rgba(51, 65, 85, 0.25)" },
        ticks: { maxTicksLimit: 10, color: "#94A3B8" },
      },
      y: {
        grid: { color: "rgba(51, 65, 85, 0.35)" },
        ticks: { color: "#94A3B8" },
      },
    },
  };

  return (
    <div className={heightClass}>
      <Line data={data} options={options} />
    </div>
  );
}
