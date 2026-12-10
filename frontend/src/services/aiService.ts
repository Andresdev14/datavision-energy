import type {
  AiChatResponse,
  AiConversationSummary,
  AiInsightsResponse,
} from "../interfaces";
import { apiRequest } from "./apiClient";

export const aiService = {
  getInsights(datasetId: number): Promise<AiInsightsResponse> {
    return apiRequest<AiInsightsResponse>(`/api/v1/ai/${datasetId}/insights`, {
      method: "GET",
    });
  },

  sendChat(
    datasetId: number,
    question: string,
    conversationId?: number
  ): Promise<AiChatResponse> {
    return apiRequest<AiChatResponse>(`/api/v1/ai/${datasetId}/chat`, {
      method: "POST",
      body: JSON.stringify({
        question,
        conversation_id: conversationId ?? null,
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
