import type {
  CleaningExecutionResponse,
  CleaningJobSummary,
  CleaningOptionsRequest,
  DatasetProfileResponse,
} from "../interfaces";
import { apiRequest } from "./apiClient";

export const processingService = {
  getProfile(datasetId: number, useProcessed = false): Promise<DatasetProfileResponse> {
    const params = new URLSearchParams({ use_processed: String(useProcessed) });
    return apiRequest<DatasetProfileResponse>(
      `/api/v1/processing/${datasetId}/profile?${params.toString()}`,
      { method: "GET" }
    );
  },

  runCleaning(
    datasetId: number,
    options: CleaningOptionsRequest
  ): Promise<CleaningExecutionResponse> {
    return apiRequest<CleaningExecutionResponse>(`/api/v1/processing/${datasetId}/clean`, {
      method: "POST",
      body: JSON.stringify(options),
    });
  },

  getHistory(datasetId: number): Promise<CleaningJobSummary[]> {
    return apiRequest<CleaningJobSummary[]>(`/api/v1/processing/${datasetId}/history`, {
      method: "GET",
    });
  },
};
