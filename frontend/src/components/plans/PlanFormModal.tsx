"use client";

import React, { useEffect, useState } from "react";
import { Modal } from "@/components/ui/Modal";
import { Input } from "@/components/ui/Input";
import { Button } from "@/components/ui/Button";
import { Toggle } from "@/components/ui/Toggle";
import { Plan, PlanCreateInput, PlanUpdateInput } from "@/types";

export interface PlanFormModalProps {
  isOpen: boolean;
  onClose: () => void;
  /** When provided, the modal edits this plan; otherwise it creates a new one. */
  plan?: Plan | null;
  onSubmit: (data: PlanCreateInput | PlanUpdateInput) => Promise<void>;
  isSubmitting?: boolean;
}

const toStr = (v: number | null | undefined) => (v === null || v === undefined ? "" : String(v));

export const PlanFormModal: React.FC<PlanFormModalProps> = ({
  isOpen,
  onClose,
  plan,
  onSubmit,
  isSubmitting = false,
}) => {
  const isEdit = !!plan;

  const [name, setName] = useState("");
  const [displayName, setDisplayName] = useState("");
  const [description, setDescription] = useState("");
  const [priceMajor, setPriceMajor] = useState(""); // in currency units (e.g. rupees)
  const [currency, setCurrency] = useState("INR");
  const [maxDocuments, setMaxDocuments] = useState("");
  const [maxMessages, setMaxMessages] = useState("");
  const [isActive, setIsActive] = useState(true);
  const [answerCustomization, setAnswerCustomization] = useState(false);
  const [error, setError] = useState<string | null>(null);

  // (Re)seed the form whenever it opens or the target plan changes.
  useEffect(() => {
    if (!isOpen) return;
    setError(null);
    setName(plan?.name ?? "");
    setDisplayName(plan?.display_name ?? "");
    setDescription(plan?.description ?? "");
    setPriceMajor(
      plan?.price_cents === null || plan?.price_cents === undefined
        ? ""
        : String(plan.price_cents / 100)
    );
    setCurrency(plan?.currency ?? "INR");
    setMaxDocuments(toStr(plan?.max_documents));
    setMaxMessages(toStr(plan?.max_messages_per_month));
    setIsActive(plan?.is_active ?? true);
    setAnswerCustomization(plan?.features?.answer_customization ?? false);
  }, [isOpen, plan]);

  const numOrNull = (s: string): number | null => {
    const t = s.trim();
    if (t === "") return null; // empty = unlimited
    const n = Number(t);
    return Number.isFinite(n) ? Math.trunc(n) : null;
  };

  const handleSubmit = async () => {
    setError(null);
    if (!isEdit) {
      if (!/^[a-z0-9][a-z0-9_-]*$/.test(name.trim())) {
        setError("Plan key must be lowercase letters, numbers, hyphens or underscores (e.g. 'enterprise').");
        return;
      }
    }
    const priceCents =
      priceMajor.trim() === "" ? null : Math.round(Number(priceMajor) * 100);

    const base = {
      display_name: displayName.trim() || null,
      description: description.trim() || null,
      price_cents: priceCents,
      currency: currency.trim().toUpperCase() || "INR",
      max_documents: numOrNull(maxDocuments),
      max_messages_per_month: numOrNull(maxMessages),
      features: { answer_customization: answerCustomization },
      is_active: isActive,
    };

    try {
      if (isEdit) {
        await onSubmit(base as PlanUpdateInput);
      } else {
        await onSubmit({ name: name.trim().toLowerCase(), ...base } as PlanCreateInput);
      }
      onClose();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to save plan.");
    }
  };

  return (
    <Modal
      isOpen={isOpen}
      onClose={onClose}
      title={isEdit ? `Edit plan: ${plan?.name}` : "New plan"}
      description="Define the plan key, pricing, and usage limits. Leave a limit empty for unlimited."
      size="lg"
      footer={
        <div className="flex items-center justify-end gap-2">
          <Button variant="secondary" size="sm" onClick={onClose} disabled={isSubmitting}>
            Cancel
          </Button>
          <Button variant="accent" size="sm" onClick={handleSubmit} disabled={isSubmitting}>
            {isSubmitting ? "Saving…" : isEdit ? "Save changes" : "Create plan"}
          </Button>
        </div>
      }
    >
      <div className="space-y-4">
        {error && (
          <div className="rounded-xl bg-rose-50 border border-rose-200 text-rose-700 text-xs px-3 py-2">
            {error}
          </div>
        )}

        <Input
          label="Plan key"
          value={name}
          onChange={(e) => setName(e.target.value)}
          placeholder="enterprise"
          disabled={isEdit}
          hint={isEdit ? "The plan key can't be changed." : "Lowercase id used internally (e.g. 'enterprise')."}
        />
        <Input
          label="Display name"
          value={displayName}
          onChange={(e) => setDisplayName(e.target.value)}
          placeholder="Enterprise"
        />
        <Input
          label="Description"
          value={description}
          onChange={(e) => setDescription(e.target.value)}
          placeholder="For large teams with high volume"
        />

        <div className="grid grid-cols-2 gap-3">
          <Input
            label={`Price (${currency || "INR"})`}
            type="number"
            value={priceMajor}
            onChange={(e) => setPriceMajor(e.target.value)}
            placeholder="0"
            hint="Per month. Empty = not set."
          />
          <Input
            label="Currency"
            value={currency}
            onChange={(e) => setCurrency(e.target.value)}
            placeholder="INR"
          />
        </div>

        <div className="grid grid-cols-2 gap-3">
          <Input
            label="Max documents"
            type="number"
            value={maxDocuments}
            onChange={(e) => setMaxDocuments(e.target.value)}
            placeholder="Unlimited"
            hint="Empty = unlimited."
          />
          <Input
            label="Max messages / month"
            type="number"
            value={maxMessages}
            onChange={(e) => setMaxMessages(e.target.value)}
            placeholder="Unlimited"
            hint="Empty = unlimited."
          />
        </div>

        <div className="flex items-center justify-between rounded-xl bg-[#f8fbf9] border border-[#d8f3dc] px-3 py-2.5">
          <div>
            <div className="text-xs font-semibold text-[#1b4332]">Answer style customization</div>
            <div className="text-[11px] text-[#52796f]">
              Brands on this plan can set the tone, length and formatting of their bot&apos;s answers.
            </div>
          </div>
          <Toggle checked={answerCustomization} onChange={setAnswerCustomization} />
        </div>

        <div className="flex items-center justify-between rounded-xl bg-[#f8fbf9] border border-[#d8f3dc] px-3 py-2.5">
          <div>
            <div className="text-xs font-semibold text-[#1b4332]">Active</div>
            <div className="text-[11px] text-[#52796f]">Inactive plans can't be assigned and skip quota limits.</div>
          </div>
          <Toggle checked={isActive} onChange={setIsActive} />
        </div>
      </div>
    </Modal>
  );
};
