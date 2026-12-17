# 21 — Enterprise-Readiness Roadmap

> **Status:** Living roadmap. Captures the gap between the current (hardened MVP+) platform and an enterprise-grade SaaS, and the order we'll close it.
> **Date:** 2026-12-08

## Where we are
The platform is a well-hardened MVP+: strict multi-tenancy, security gates 0–4, input/output guardrails, semantic cache, red-team suite, and a production-ready RAG bot. It is **not yet enterprise-grade** — the pillars below are missing.

## Roadmap (in priority order)

### 1. Plan management — ✅ DONE
Subscription plans are a real, superadmin-managed entity instead of hardcoded strings.
- **Delivered:** `Plan` DB table (seeded trial/starter/pro), superadmin CRUD API (`/api/v1/admin/plans`) and a **Plans** panel in the superadmin portal (add / edit / activate-deactivate / delete). Quotas read limits from the DB plan (fallback to config defaults). Deleting a plan that brands use is blocked (deactivate instead). `null` limit = unlimited.
- **Plan features (feature flags):** each plan carries a `features` object, so capabilities can be sold per plan. First flag: `answer_customization` (see "Brand answer-style customization" below). Seeded on for starter/pro, off for trial; superadmin toggles it per plan in the Plans panel.
- **Known gap:** there is no way yet to move an *existing* brand to a different plan (the plan is chosen at onboarding). Add `PATCH /admin/brands/{id}/plan` + a plan picker on the brand page.

### 1b. Brand answer-style customization — ✅ DONE (plan-gated)
Brands tune how the bot sounds, via **Settings → Answer Style** in their dashboard.
- **Controls:** tone slider (Casual · Friendly · Polite · Professional · Formal), length slider (Brief · Balanced · Detailed), formatting (Plain text · Short paragraphs · Bullet points), plus "bold key details" and "use emojis" switches.
- **Safe by design:** each value maps to a fixed, server-side instruction; a brand can never inject free text into the prompt. The style block is appended after the grounding/safety rules and states it can never override them. Formatting is limited to what the widget renders (bold, `- ` bullets, paragraphs).
- **Plan gating:** only brands whose plan has `answer_customization` can save settings (403 otherwise); saved settings are ignored — not deleted — if the plan later loses the feature.
- **Natural tone:** tones are a voice (word choice and phrasing), not a canned greeting. The bot is told not to open every reply with a greeting or "thank you", to use courtesy only where it fits (first reply, apologising, declining) and never to repeat an opener within a conversation. It is also told to follow the current style even if earlier replies in the chat used another one.
- **No stale answers:** the answer cache is keyed by a fingerprint of the model, base rules and the brand's style block, so a changed style (settings saved, a plan gaining/losing the feature, even a wording update) can never be served an old cached answer — no explicit clearing and no restart. Document changes still bump a per-brand cache version.
- **API:** `GET/PUT/DELETE /api/v1/tenants/me/bot-settings`. Stored as `tenants.bot_settings` (JSONB); moves to per-bot config when the multi-bot design (doc 19) is built.
- **Not covered:** canned replies (refusals, identity intro) keep their fixed wording.

### 2. Payments & billing — ❌ later
Recurring subscriptions on top of plans: Stripe integration, invoices, usage metering (`usage_events` table), overage/proration, trial→paid, upgrade/downgrade flows.

### 3. Enterprise authentication — ❌ later
SSO (SAML / OIDC) — the top enterprise requirement — plus MFA/2FA, SCIM provisioning, JWT revocation / token versioning, and granular roles/permissions beyond the current three string roles.

### 4. Team & user management — ❌ later
Multiple users per brand, invite flow, role assignment UI, and API key rotation/revocation (today each tenant has one static public key).

### 5. Analytics & bot depth — ❌ later
Conversation analytics (volume, deflection rate, top/unanswered questions, CSAT), 👍/👎 feedback, conversation export, human handoff / live-agent escalation, SSE streaming, multi-channel (WhatsApp/Slack).

### 6. Reliability, scale & compliance — ❌ later
Durable job queue for ingestion (Celery/RQ — today's `BackgroundTasks` are lost on restart), Postgres RLS (defense-in-depth isolation), observability (metrics, error tracking, alerting), backups/DR, and GDPR/data-retention + right-to-erasure + SOC2 posture.

### 7. Multiple bot types — ❌ later (see [`19-multi-bot-architecture.md`](19-multi-bot-architecture.md))
Introduce the `bots` entity and BotType registry so a tenant can run several bot types (RAG support, lead-gen, FAQ-only, tool-using) and channels. **Do this before onboarding a second bot type** — retrofitting `bot_id` after real data exists is costly.

## Notes
- Each item is independent enough to ship on its own branch/PR.
- Plan management (1) is the foundation for billing (2).
- The full gap analysis that produced this list is in the conversation; this doc is the actionable summary.

🤖 Generated with [Claude Code](https://claude.com/claude-code)
