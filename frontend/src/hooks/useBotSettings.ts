"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { tenantApi } from "@/lib/api";
import { BotSettings, BotSettingsResponse } from "@/types";

export const botSettingsQueryKey = ["tenant", "bot-settings"] as const;

export function useBotSettings() {
  const queryClient = useQueryClient();

  const query = useQuery({
    queryKey: botSettingsQueryKey,
    queryFn: tenantApi.getBotSettings,
  });

  const setCache = (data: BotSettingsResponse) =>
    queryClient.setQueryData(botSettingsQueryKey, data);

  const saveMutation = useMutation({
    mutationFn: (data: BotSettings) => tenantApi.updateBotSettings(data),
    onSuccess: setCache,
  });

  const resetMutation = useMutation({
    mutationFn: () => tenantApi.resetBotSettings(),
    onSuccess: setCache,
  });

  return {
    data: query.data,
    isLoading: query.isLoading,
    save: saveMutation.mutateAsync,
    isSaving: saveMutation.isPending,
    reset: resetMutation.mutateAsync,
    isResetting: resetMutation.isPending,
  };
}
