"use client";

import React, { useState } from "react";
import { usePlans } from "@/hooks/usePlans";
import { Plan, PlanCreateInput, PlanUpdateInput } from "@/types";
import { PageHeader } from "@/components/layout/PageHeader";
import { GlassCard } from "@/components/ui/GlassCard";
import { Button } from "@/components/ui/Button";
import { Badge } from "@/components/ui/Badge";
import { Spinner } from "@/components/ui/Spinner";
import { EmptyState } from "@/components/ui/EmptyState";
import { ConfirmDialog } from "@/components/ui/ConfirmDialog";
import { PlanFormModal } from "@/components/plans/PlanFormModal";
import { useToast } from "@/contexts/ToastContext";
import { PiPlusLight, PiStackLight } from "react-icons/pi";

const fmtLimit = (v: number | null | undefined) =>
  v === null || v === undefined ? "Unlimited" : v.toLocaleString();

const fmtPrice = (cents: number | null | undefined, currency: string) =>
  cents === null || cents === undefined
    ? "—"
    : `${currency} ${(cents / 100).toLocaleString()}`;

export default function AdminPlansPage() {
  const {
    plans,
    isLoading,
    createPlan,
    isCreating,
    updatePlan,
    isUpdating,
    deletePlan,
    isDeleting,
  } = usePlans();
  const { toast } = useToast();

  const [isFormOpen, setIsFormOpen] = useState(false);
  const [editing, setEditing] = useState<Plan | null>(null);
  const [toDelete, setToDelete] = useState<Plan | null>(null);

  const openCreate = () => {
    setEditing(null);
    setIsFormOpen(true);
  };
  const openEdit = (plan: Plan) => {
    setEditing(plan);
    setIsFormOpen(true);
  };

  const handleSubmit = async (data: PlanCreateInput | PlanUpdateInput) => {
    if (editing) {
      await updatePlan({ id: editing.id, data });
      toast.success(`Plan "${editing.name}" updated.`);
    } else {
      await createPlan(data as PlanCreateInput);
      toast.success("Plan created.");
    }
  };

  const toggleActive = async (plan: Plan) => {
    try {
      await updatePlan({ id: plan.id, data: { is_active: !plan.is_active } });
      toast.success(`Plan "${plan.name}" ${plan.is_active ? "deactivated" : "activated"}.`);
    } catch (e) {
      toast.error(e instanceof Error ? e.message : "Failed to update plan.");
    }
  };

  const confirmDelete = async () => {
    if (!toDelete) return;
    try {
      await deletePlan(toDelete.id);
      toast.success(`Plan "${toDelete.name}" deleted.`);
      setToDelete(null);
    } catch (e) {
      // Backend blocks deleting a plan that brands use (409) with a helpful message.
      toast.error(e instanceof Error ? e.message : "Failed to delete plan.");
      setToDelete(null);
    }
  };

  return (
    <div className="space-y-6">
      <PageHeader
        title="Subscription Plans"
        description="Create, update, activate/deactivate, and delete the subscription plans and their usage limits."
        action={
          <Button variant="accent" size="sm" onClick={openCreate} leftIcon={<PiPlusLight size={16} />}>
            New Plan
          </Button>
        }
      />

      <GlassCard elevated padding="lg">
        {isLoading ? (
          <div className="flex justify-center py-12">
            <Spinner />
          </div>
        ) : plans.length === 0 ? (
          <EmptyState
            icon={<PiStackLight size={28} />}
            title="No plans yet"
            description="Create your first subscription plan to define document and message limits."
          />
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="text-left text-[11px] uppercase tracking-wide text-[#52796f] border-b border-[#e0ece4]">
                  <th className="py-2.5 pr-4 font-semibold">Plan</th>
                  <th className="py-2.5 pr-4 font-semibold">Documents</th>
                  <th className="py-2.5 pr-4 font-semibold">Messages / mo</th>
                  <th className="py-2.5 pr-4 font-semibold">Price</th>
                  <th className="py-2.5 pr-4 font-semibold">Answer style</th>
                  <th className="py-2.5 pr-4 font-semibold">Status</th>
                  <th className="py-2.5 pr-2 font-semibold text-right">Actions</th>
                </tr>
              </thead>
              <tbody>
                {plans.map((plan) => (
                  <tr key={plan.id} className="border-b border-[#f1faee] last:border-0">
                    <td className="py-3 pr-4">
                      <div className="font-semibold text-[#1b4332]">
                        {plan.display_name || plan.name}
                      </div>
                      <div className="text-[11px] text-[#6b8f7e] font-mono">{plan.name}</div>
                    </td>
                    <td className="py-3 pr-4 text-[#2d4a3e]">{fmtLimit(plan.max_documents)}</td>
                    <td className="py-3 pr-4 text-[#2d4a3e]">{fmtLimit(plan.max_messages_per_month)}</td>
                    <td className="py-3 pr-4 text-[#2d4a3e]">{fmtPrice(plan.price_cents, plan.currency)}</td>
                    <td className="py-3 pr-4">
                      <Badge variant={plan.features?.answer_customization ? "success" : "neutral"} size="sm">
                        {plan.features?.answer_customization ? "Included" : "Not included"}
                      </Badge>
                    </td>
                    <td className="py-3 pr-4">
                      <Badge variant={plan.is_active ? "success" : "neutral"} size="sm">
                        {plan.is_active ? "Active" : "Inactive"}
                      </Badge>
                    </td>
                    <td className="py-3 pr-2">
                      <div className="flex items-center justify-end gap-1.5">
                        <Button variant="ghost" size="sm" onClick={() => openEdit(plan)}>
                          Edit
                        </Button>
                        <Button
                          variant="secondary"
                          size="sm"
                          onClick={() => toggleActive(plan)}
                          disabled={isUpdating}
                        >
                          {plan.is_active ? "Deactivate" : "Activate"}
                        </Button>
                        <Button variant="danger" size="sm" onClick={() => setToDelete(plan)}>
                          Delete
                        </Button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </GlassCard>

      <PlanFormModal
        isOpen={isFormOpen}
        onClose={() => setIsFormOpen(false)}
        plan={editing}
        onSubmit={handleSubmit}
        isSubmitting={isCreating || isUpdating}
      />

      <ConfirmDialog
        isOpen={!!toDelete}
        onClose={() => setToDelete(null)}
        onConfirm={confirmDelete}
        title="Delete plan"
        message={
          toDelete
            ? `Delete the "${toDelete.name}" plan? This can't be undone. (Blocked if any brand is using it — deactivate instead.)`
            : ""
        }
        confirmText="Delete"
        variant="danger"
        isLoading={isDeleting}
      />
    </div>
  );
}
