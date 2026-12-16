/** Feature flags a plan can unlock. Mirrors backend PlanFeatures. */
export interface PlanFeatures {
  answer_customization: boolean;
}

export interface Plan {
  id: string;
  name: string;
  display_name?: string | null;
  description?: string | null;
  price_cents?: number | null;
  currency: string;
  max_documents?: number | null;
  max_messages_per_month?: number | null;
  features: PlanFeatures;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface PlanListResponse {
  plans: Plan[];
  total: number;
}

export interface PlanCreateInput {
  name: string;
  display_name?: string | null;
  description?: string | null;
  price_cents?: number | null;
  currency?: string;
  max_documents?: number | null;
  max_messages_per_month?: number | null;
  features?: PlanFeatures;
  is_active?: boolean;
}

// `name` is the immutable plan key, so it can't be updated.
export type PlanUpdateInput = Partial<Omit<PlanCreateInput, "name">>;
