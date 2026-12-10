import type {
  AnalyticsDashboardResponse,
  AnalyticsFilterParams,
  AnomalyItem,
  ForecastSummary,
} from "../interfaces";
import { apiRequest } from "./apiClient";

function buildFilterQuery(filters?: AnalyticsFilterParams): string {
  if (!filters) return "";
  const params = new URLSearchParams();
  if (filters.horizon_days !== undefined) params.set("horizon_days", String(filters.horizon_days));
  if (filters.start_date) params.set("start_date", filters.start_date);
  if (filters.end_date) params.set("end_date", filters.end_date);
  if (filters.sede_id) params.set("sede_id", filters.sede_id);
  if (filters.zona_circuito) params.set("zona_circuito", filters.zona_circuito);
  if (filters.franja_tarifaria) params.set("franja_tarifaria", filters.franja_tarifaria);
  const qs = params.toString();
  return qs ? `?${qs}` : "";
}

export const analyticsService = {
  runAnalysis(datasetId: number, horizonDays = 7): Promise<AnalyticsDashboardResponse> {
    return apiRequest<AnalyticsDashboardResponse>(
      `/api/v1/analytics/${datasetId}/run?horizon_days=${horizonDays}`,
      { method: "POST" }
    );
  },

  getDashboard(
    datasetId: number,
    filters?: AnalyticsFilterParams
  ): Promise<AnalyticsDashboardResponse> {
    const qs = buildFilterQuery(filters);
    return apiRequest<AnalyticsDashboardResponse>(
      `/api/v1/analytics/${datasetId}/dashboard${qs}`,
      { method: "GET" }
    );
  },

  getAnomalies(datasetId: number): Promise<AnomalyItem[]> {
    return apiRequest<AnomalyItem[]>(`/api/v1/analytics/${datasetId}/anomalies`, {
      method: "GET",
    });
  },

  getForecast(datasetId: number, horizonDays = 7): Promise<ForecastSummary> {
    return apiRequest<ForecastSummary>(
      `/api/v1/analytics/${datasetId}/forecast?horizon_days=${horizonDays}`,
      { method: "GET" }
    );
  },
};
