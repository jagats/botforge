"use client";

import React, { useEffect, useState } from "react";
import { GlassCard } from "@/components/ui/GlassCard";
import { Button } from "@/components/ui/Button";
import { Toggle } from "@/components/ui/Toggle";
import { Slider } from "@/components/ui/Slider";
import { Spinner } from "@/components/ui/Spinner";
import { useBotSettings } from "@/hooks/useBotSettings";
import { useToast } from "@/contexts/ToastContext";
import { AnswerFormat, BotSettings } from "@/types";
import { PiLockSimpleLight, PiSlidersHorizontalLight } from "react-icons/pi";

const TONE_MARKS = ["Casual", "Friendly", "Polite", "Professional", "Formal"];
const TONE_SAMPLES = [
  "Hey there! Happy to help — what would you like to know?",
  "Hi! Happy to help. What would you like to know?",
  "Hello, thank you for your question. I'd be glad to help.",
  "Good day. Here is the information you requested.",
  "Good day. Please find the requested information below.",
];

const LENGTH_MARKS = ["Brief", "Balanced", "Detailed"];
const LENGTH_HINTS = [
  "One or two short sentences.",
  "Short, complete answers.",
  "Fuller explanations — still only from your documents.",
];

const FORMAT_OPTIONS: { value: AnswerFormat; title: string; desc: string }[] = [
  { value: "plain", title: "Plain text", desc: "Simple sentences. No lists or bold." },
  { value: "paragraphs", title: "Short paragraphs", desc: "Easy to scan. A good default." },
  { value: "bullets", title: "Bullet points", desc: "Lists for items and steps." },
];

const Section: React.FC<{ title: string; hint?: string; children: React.ReactNode }> = ({
  title,
  hint,
  children,
}) => (
  <div className="space-y-2.5">
    <div>
      <div className="text-xs font-semibold text-[#2d4a3e]">{title}</div>
      {hint && <div className="text-[11px] text-[#6b8f7e] mt-0.5">{hint}</div>}
    </div>
    {children}
  </div>
);

export const AnswerStyleSettings: React.FC = () => {
  const { data, isLoading, save, isSaving, reset, isResetting } = useBotSettings();
  const { toast } = useToast();
  const [draft, setDraft] = useState<BotSettings | null>(null);

  // Re-seed the draft whenever the saved settings change (first load, save, reset).
  useEffect(() => {
    if (data) setDraft(data.settings);
  }, [data]);

  if (isLoading || !data || !draft) {
    return (
      <GlassCard elevated padding="lg">
        <div className="flex justify-center py-8">
          <Spinner />
        </div>
      </GlassCard>
    );
  }

  const locked = !data.allowed;
  const dirty = JSON.stringify(draft) !== JSON.stringify(data.settings);
  const update = (patch: Partial<BotSettings>) => setDraft({ ...draft, ...patch });
  const planLabel = data.plan.charAt(0).toUpperCase() + data.plan.slice(1);

  const handleSave = async () => {
    try {
      await save(draft);
      toast.success("Answer style saved. New answers will use it right away.");
    } catch (e) {
      toast.error(e instanceof Error ? e.message : "Failed to save answer style.");
    }
  };

  const handleReset = async () => {
    try {
      await reset();
      toast.success("Answer style reset to the default.");
    } catch (e) {
      toast.error(e instanceof Error ? e.message : "Failed to reset answer style.");
    }
  };

  return (
    <GlassCard elevated padding="lg" className="space-y-6">
      <div className="pb-4 border-b border-[#e0ece4]">
        <h2 className="text-base font-bold text-[#1b4332] tracking-tight flex items-center gap-2">
          <PiSlidersHorizontalLight size={18} className="text-[#40916c]" />
          <span>Answer Style</span>
        </h2>
        <p className="text-xs text-[#52796f] mt-0.5">
          Choose how your assistant sounds and how its answers are laid out. This only changes wording and
          layout — answers still come strictly from your documents.
        </p>
      </div>

      {locked && (
        <div className="flex items-start gap-2.5 rounded-xl bg-[#fff8e6] border border-[#f5e2a8] px-3.5 py-3 text-xs text-[#7a5b00]">
          <PiLockSimpleLight size={16} className="mt-0.5 shrink-0" />
          <span>
            Answer-style customization isn&apos;t included in your <strong>{planLabel}</strong> plan. Contact
            your BotForge admin to upgrade. You can preview the options below.
          </span>
        </div>
      )}

      <Section title="Tone" hint="How friendly or formal the assistant sounds.">
        <Slider
          ariaLabel="Tone"
          value={draft.tone}
          onChange={(tone) => update({ tone })}
          marks={TONE_MARKS}
          disabled={locked}
        />
        <div className="rounded-xl bg-[#f8fbf9] border border-[#d8f3dc] px-3 py-2 text-xs text-[#2d4a3e]">
          <span className="font-semibold text-[#52796f]">Sounds like: </span>
          <em>&ldquo;{TONE_SAMPLES[draft.tone - 1]}&rdquo;</em>
        </div>
      </Section>

      <Section title="Answer length" hint="How much detail each answer gives.">
        <Slider
          ariaLabel="Answer length"
          value={draft.length}
          onChange={(length) => update({ length })}
          marks={LENGTH_MARKS}
          disabled={locked}
        />
        <div className="text-[11px] text-[#6b8f7e]">{LENGTH_HINTS[draft.length - 1]}</div>
      </Section>

      <Section title="Formatting" hint="Pick the layout that suits your brand. The chat window supports bold text and bullet lists.">
        <div role="radiogroup" aria-label="Formatting" className="grid grid-cols-1 sm:grid-cols-3 gap-2.5">
          {FORMAT_OPTIONS.map((opt) => {
            const selected = draft.format === opt.value;
            return (
              <button
                key={opt.value}
                type="button"
                role="radio"
                aria-checked={selected}
                disabled={locked}
                onClick={() => update({ format: opt.value })}
                className={`text-left rounded-xl border px-3.5 py-3 transition-all disabled:cursor-not-allowed disabled:opacity-60 ${
                  selected
                    ? "border-[#40916c] bg-[#f1faee] ring-1 ring-[#40916c]"
                    : "border-[#d8f3dc] bg-[#ffffff] hover:border-[#95d5b2]"
                }`}
              >
                <div className="text-xs font-semibold text-[#1b4332]">{opt.title}</div>
                <div className="text-[11px] text-[#52796f] mt-0.5">{opt.desc}</div>
              </button>
            );
          })}
        </div>

        <div className="space-y-2 pt-1">
          <div className="flex items-center justify-between rounded-xl bg-[#f8fbf9] border border-[#d8f3dc] px-3.5 py-2.5">
            <div>
              <div className="text-xs font-semibold text-[#1b4332]">Highlight key details in bold</div>
              <div className="text-[11px] text-[#52796f]">
                {draft.format === "plain"
                  ? "Not available with plain text."
                  : "Names, prices and dates stand out."}
              </div>
            </div>
            <Toggle
              checked={draft.highlight_key_details && draft.format !== "plain"}
              onChange={(highlight_key_details) => update({ highlight_key_details })}
              disabled={locked || draft.format === "plain"}
            />
          </div>
          <div className="flex items-center justify-between rounded-xl bg-[#f8fbf9] border border-[#d8f3dc] px-3.5 py-2.5">
            <div>
              <div className="text-xs font-semibold text-[#1b4332]">Use emojis</div>
              <div className="text-[11px] text-[#52796f]">A friendly touch, one or two per answer.</div>
            </div>
            <Toggle
              checked={draft.use_emojis}
              onChange={(use_emojis) => update({ use_emojis })}
              disabled={locked}
            />
          </div>
        </div>
      </Section>

      <div className="flex items-center justify-end gap-2 pt-2 border-t border-[#e0ece4]">
        {data.customized && (
          <Button variant="secondary" size="sm" onClick={handleReset} disabled={isResetting || isSaving}>
            {isResetting ? "Resetting…" : "Reset to default"}
          </Button>
        )}
        <Button
          variant="accent"
          size="sm"
          onClick={handleSave}
          disabled={locked || !dirty || isSaving || isResetting}
        >
          {isSaving ? "Saving…" : "Save changes"}
        </Button>
      </div>
    </GlassCard>
  );
};
