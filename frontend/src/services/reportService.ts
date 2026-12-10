import type {
  ReportCreateRequest,
  ReportItemResponse,
  ReportListResponse,
} from "../interfaces";
import { apiDownloadBlob, apiRequest } from "./apiClient";

export const reportService = {
  generate(datasetId: number, payload: ReportCreateRequest): Promise<ReportItemResponse> {
    return apiRequest<ReportItemResponse>(`/api/v1/reports/${datasetId}/generate`, {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  list(datasetId?: number): Promise<ReportListResponse> {
    const qs = datasetId !== undefined ? `?dataset_id=${datasetId}` : "";
    return apiRequest<ReportListResponse>(`/api/v1/reports/${qs}`, { method: "GET" });
  },

  async download(reportId: number, fallbackFilename: string): Promise<void> {
    const { blob, filename } = await apiDownloadBlob(`/api/v1/reports/${reportId}/download`);
    const objectUrl = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = objectUrl;
    link.download = filename ?? fallbackFilename;
    document.body.appendChild(link);
    link.click();
    link.remove();
    URL.revokeObjectURL(objectUrl);
  },
};
