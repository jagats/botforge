import { apiFetch } from "./client";
import { ApiKey, BotSettings, BotSettingsResponse, Tenant } from "@/types";

export const tenantApi = {
  getProfile: async (): Promise<Tenant> => {
    return apiFetch<Tenant>("/api/v1/tenants/me");
  },

  updateProfile: async (data: { name: string }): Promise<Tenant> => {
    return apiFetch<Tenant>("/api/v1/tenants/me", {
      method: "PATCH",
      body: JSON.stringify(data),
    });
  },

  getApiKey: async (): Promise<ApiKey> => {
    return apiFetch<ApiKey>("/api/v1/tenants/me/api-key");
  },

  getBotSettings: async (): Promise<BotSettingsResponse> => {
    return apiFetch<BotSettingsResponse>("/api/v1/tenants/me/bot-settings");
  },

  updateBotSettings: async (data: BotSettings): Promise<BotSettingsResponse> => {
    return apiFetch<BotSettingsResponse>("/api/v1/tenants/me/bot-settings", {
      method: "PUT",
      body: JSON.stringify(data),
    });
  },

  resetBotSettings: async (): Promise<BotSettingsResponse> => {
    return apiFetch<BotSettingsResponse>("/api/v1/tenants/me/bot-settings", {
      method: "DELETE",
    });
  },
};
