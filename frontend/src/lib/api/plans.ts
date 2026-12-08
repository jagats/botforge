import { apiFetch } from "./client";
import { Plan, PlanCreateInput, PlanListResponse, PlanUpdateInput } from "@/types";

export const plansApi = {
  listPlans: async (): Promise<PlanListResponse> => {
    return apiFetch<PlanListResponse>("/api/v1/admin/plans");
  },

  createPlan: async (data: PlanCreateInput): Promise<Plan> => {
    return apiFetch<Plan>("/api/v1/admin/plans", {
      method: "POST",
      body: JSON.stringify(data),
    });
  },

  updatePlan: async (id: string, data: PlanUpdateInput): Promise<Plan> => {
    return apiFetch<Plan>(`/api/v1/admin/plans/${id}`, {
      method: "PATCH",
      body: JSON.stringify(data),
    });
  },

  deletePlan: async (id: string): Promise<void> => {
    await apiFetch<void>(`/api/v1/admin/plans/${id}`, {
      method: "DELETE",
    });
  },
};
