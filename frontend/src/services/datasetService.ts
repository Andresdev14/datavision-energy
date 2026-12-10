import type {
  DatasetPreviewResponse,
  DatasetRecord,
  DatasetUploadResponse,
  ExternalSyncRequest,
  ExternalSyncResponse,
  MessageResponse,
} from "../interfaces";
import { apiRequest } from "./apiClient";

export const datasetService = {
  list(): Promise<DatasetRecord[]> {
    return apiRequest<DatasetRecord[]>("/api/v1/datasets/", { method: "GET" });
  },

  getById(datasetId: number): Promise<DatasetRecord> {
    return apiRequest<DatasetRecord>(`/api/v1/datasets/${datasetId}`, { method: "GET" });
  },

  uploadFile(file: File, customName?: string): Promise<DatasetUploadResponse> {
    const formData = new FormData();
    formData.append("file", file);
    if (customName && customName.trim().length > 0) {
      formData.append("name", customName.trim());
    }
    return apiRequest<DatasetUploadResponse>("/api/v1/datasets/upload", {
      method: "POST",
      body: formData,
    });
  },

  loadSample(): Promise<DatasetUploadResponse> {
    return apiRequest<DatasetUploadResponse>("/api/v1/datasets/load-sample", {
      method: "POST",
    });
  },

  loadBenchmark(): Promise<DatasetUploadResponse> {
    return apiRequest<DatasetUploadResponse>("/api/v1/datasets/load-benchmark", {
      method: "POST",
    });
  },

  preview(
    datasetId: number,
    version: "auto" | "raw" | "processed" = "auto",
    limit = 20,
    offset = 0
  ): Promise<DatasetPreviewResponse> {
    const params = new URLSearchParams({
      version,
      limit: String(limit),
      offset: String(offset),
    });
    return apiRequest<DatasetPreviewResponse>(
      `/api/v1/datasets/${datasetId}/preview?${params.toString()}`,
      { method: "GET" }
    );
  },

  syncExternal(datasetId: number, payload: ExternalSyncRequest): Promise<ExternalSyncResponse> {
    return apiRequest<ExternalSyncResponse>(`/api/v1/datasets/${datasetId}/sync-external`, {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  remove(datasetId: number): Promise<MessageResponse> {
    return apiRequest<MessageResponse>(`/api/v1/datasets/${datasetId}`, {
      method: "DELETE",
    });
  },
};
