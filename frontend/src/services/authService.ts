import type {
  LoginPayload,
  MessageResponse,
  PasswordRecoverResponse,
  RegisterPayload,
  TokenResponse,
  UserProfile,
} from "../interfaces";
import { apiRequest } from "./apiClient";

export const authService = {
  login(payload: LoginPayload): Promise<TokenResponse> {
    return apiRequest<TokenResponse>(
      "/api/v1/auth/login",
      { method: "POST", body: JSON.stringify(payload) },
      false
    );
  },

  register(payload: RegisterPayload): Promise<TokenResponse> {
    return apiRequest<TokenResponse>(
      "/api/v1/auth/register",
      { method: "POST", body: JSON.stringify(payload) },
      false
    );
  },

  me(): Promise<UserProfile> {
    return apiRequest<UserProfile>("/api/v1/auth/me", { method: "GET" }, true);
  },

  recoverPassword(email: string): Promise<PasswordRecoverResponse> {
    return apiRequest<PasswordRecoverResponse>(
      "/api/v1/auth/recover",
      { method: "POST", body: JSON.stringify({ email }) },
      false
    );
  },

  resetPassword(token: string, newPassword: string): Promise<MessageResponse> {
    return apiRequest<MessageResponse>(
      "/api/v1/auth/reset-password",
      { method: "POST", body: JSON.stringify({ token, new_password: newPassword }) },
      false
    );
  },
};
