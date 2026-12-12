import type {
  AiAnalysisMode,
  AiChatResponse,
  AiConnectionTestResponse,
  AiConversationSummary,
  AiInsightsResponse,
  AiRuntimeConfig,
  AiStatusResponse,
} from "../interfaces";
import { apiRequest } from "./apiClient";

function buildAiHeaders(config?: AiRuntimeConfig): Record<string, string> | undefined {
  const key = config?.openRouterKey?.trim();
  if (!key) return undefined;
  return { "X-OpenRouter-Key": key };
}

export const aiService = {
  getStatus(): Promise<AiStatusResponse> {
    return apiRequest<AiStatusResponse>("/api/v1/ai/status", {
      method: "GET",
    });
  },

  testConnection(config: AiRuntimeConfig): Promise<AiConnectionTestResponse> {
    return apiRequest<AiConnectionTestResponse>("/api/v1/ai/test-connection", {
      method: "POST",
      headers: buildAiHeaders(config),
      body: JSON.stringify({ model: config.model || null }),
    });
  },

  getInsights(datasetId: number, config?: AiRuntimeConfig): Promise<AiInsightsResponse> {
    const params = new URLSearchParams();
    if (config?.model) params.set("model", config.model);
    const qs = params.toString() ? `?${params.toString()}` : "";
    return apiRequest<AiInsightsResponse>(`/api/v1/ai/${datasetId}/insights${qs}`, {
      method: "GET",
      headers: buildAiHeaders(config),
    });
  },

  sendChat(
    datasetId: number,
    question: string,
    conversationId?: number,
    analysisMode: AiAnalysisMode = "general",
    config?: AiRuntimeConfig
  ): Promise<AiChatResponse> {
    return apiRequest<AiChatResponse>(`/api/v1/ai/${datasetId}/chat`, {
      method: "POST",
      headers: buildAiHeaders(config),
      body: JSON.stringify({
        question,
        conversation_id: conversationId ?? null,
        model: config?.model || null,
        analysis_mode: analysisMode,
      }),
    });
  },

  listConversations(datasetId: number): Promise<AiConversationSummary[]> {
    return apiRequest<AiConversationSummary[]>(`/api/v1/ai/${datasetId}/conversations`, {
      method: "GET",
    });
  },

  getConversation(datasetId: number, conversationId: number): Promise<AiChatResponse> {
    return apiRequest<AiChatResponse>(
      `/api/v1/ai/${datasetId}/conversations/${conversationId}`,
      { method: "GET" }
    );
  },
};
