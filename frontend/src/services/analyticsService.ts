import type {
  AnalyticsDashboardResponse,
  AnalyticsFilterParams,
  AnomalyItem,
  DatasetComparisonResponse,
  EfficiencyScoreResponse,
  ForecastSummary,
  WhatIfSimulationRequest,
  WhatIfSimulationResponse,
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

  getEfficiencyScore(
    datasetId: number,
    monthlyBudgetUsd = 3500
  ): Promise<EfficiencyScoreResponse> {
    return apiRequest<EfficiencyScoreResponse>(
      `/api/v1/analytics/${datasetId}/efficiency-score?monthly_budget_usd=${monthlyBudgetUsd}`,
      { method: "GET" }
    );
  },

  simulateWhatIf(
    datasetId: number,
    payload: WhatIfSimulationRequest
  ): Promise<WhatIfSimulationResponse> {
    return apiRequest<WhatIfSimulationResponse>(`/api/v1/analytics/${datasetId}/simulate`, {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  compareDatasets(datasetAId: number, datasetBId: number): Promise<DatasetComparisonResponse> {
    return apiRequest<DatasetComparisonResponse>(
      `/api/v1/analytics/compare?dataset_a_id=${datasetAId}&dataset_b_id=${datasetBId}`,
      { method: "GET" }
    );
  },
};
