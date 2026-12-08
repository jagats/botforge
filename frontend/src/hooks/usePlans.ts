"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { plansApi } from "@/lib/api";
import { PlanCreateInput, PlanUpdateInput } from "@/types";

export const planQueryKeys = {
  all: ["plans"] as const,
};

export function usePlans() {
  const queryClient = useQueryClient();

  const plansQuery = useQuery({
    queryKey: planQueryKeys.all,
    queryFn: plansApi.listPlans,
  });

  const invalidate = () =>
    queryClient.invalidateQueries({ queryKey: planQueryKeys.all });

  const createPlanMutation = useMutation({
    mutationFn: (data: PlanCreateInput) => plansApi.createPlan(data),
    onSuccess: invalidate,
  });

  const updatePlanMutation = useMutation({
    mutationFn: ({ id, data }: { id: string; data: PlanUpdateInput }) =>
      plansApi.updatePlan(id, data),
    onSuccess: invalidate,
  });

  const deletePlanMutation = useMutation({
    mutationFn: (id: string) => plansApi.deletePlan(id),
    onSuccess: invalidate,
  });

  return {
    plans: plansQuery.data?.plans || [],
    total: plansQuery.data?.total || 0,
    isLoading: plansQuery.isLoading,
    refetch: plansQuery.refetch,
    createPlan: createPlanMutation.mutateAsync,
    isCreating: createPlanMutation.isPending,
    updatePlan: updatePlanMutation.mutateAsync,
    isUpdating: updatePlanMutation.isPending,
    deletePlan: deletePlanMutation.mutateAsync,
    isDeleting: deletePlanMutation.isPending,
  };
}
