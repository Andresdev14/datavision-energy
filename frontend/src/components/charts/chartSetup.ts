import {
  ArcElement,
  BarElement,
  CategoryScale,
  Chart as ChartJS,
  Filler,
  Legend,
  LinearScale,
  LineElement,
  PointElement,
  Title,
  Tooltip,
} from "chart.js";

ChartJS.register(
  CategoryScale,
  LinearScale,
  PointElement,
  LineElement,
  BarElement,
  ArcElement,
  Title,
  Tooltip,
  Legend,
  Filler
);

ChartJS.defaults.color = "#94A3B8";
ChartJS.defaults.font.family = "'Inter', system-ui, sans-serif";
ChartJS.defaults.borderColor = "rgba(51, 65, 85, 0.45)";

export { ChartJS };
