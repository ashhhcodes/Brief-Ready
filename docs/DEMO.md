# BriefReady — 3-Minute Round 2 Demo Script

> **Pre-demo prep:** Start `python -m backend.launch --rules-only` (or `--warmup` if demonstrating local AI), launch `frontend/` (`npm run dev`), keep browser zoom at 100%, and close unrelated tabs.

> **Pre-Recording Warm-Up:** About 2 minutes before recording or judging, request `GET https://brief-ready-ba7d.onrender.com/health`. Render's free tier may need to wake; allow up to 90 seconds for the first response.

## `0:00 – 0:25` | Problem & Product Promise
- **Screen:** Stage 1 — Paste Request.
- **Say:** *"Freelance web developers quote from messy client messages where vague goals, exclusions, and late replies cause costly scope creep. BriefReady turns raw requests into an evidence-backed brief — every confirmed item cites an exact quote, missing fields stay 'To be confirmed', and nothing is approved without a human."*
- **Action:** Point out the privacy badge (*"Stateless session — nothing is stored permanently"*) and the `Rules-only active` health pill.

## `0:25 – 1:05` | Stage 1 → Stage 2: Exact Grounding & Negation
- **Action:** Click **Two-page site (Round 2 demo)** (`"Build a two-page website with Home and Contact. I'll provide the logo. Make it modern and launch ASAP. No online payments."`) and click **Analyze request**.
- **Show:**
  - Click **Pages & Sitemap** (`"with Home and Contact"`) → amber highlight lands on exact substring in the original text.
  - Show **Unclear** (`"Make it modern and launch ASAP"`), **Excluded** (`"No online payments"` kept strictly out of tasks), and **Missing** fields saying **To be confirmed**.
  - Point to **Top client questions** (max 5, deterministic fallback even offline).

## `1:05 – 1:45` | Scope Guard & Reply Update
- **Action:** In **Add custom task / edit item**, select `Pages & Sitemap`, type `"Build a contact form"`, and click **Validate & add to Proposed**.
- **Show:** `POST /check` returns `UNAPPROVED_SCOPE_ADDITION` (**Blocked** pill). Item stays inside **Proposed**, never enters the verified checklist.
- **Action:** In **Add client reply**, paste `"Display the email address only. We don't need a form."` and click **Append reply & re-analyze**.
- **Show:** Revision bumps, R1 appears with `source_index: 1`, and the exclusion updates cleanly.

## `1:45 – 2:20` | Stage 3: Conflicts & Explicit Human Approval
- **Action:** Switch to a new brief → load **Conflicting launch dates** (`R2: 12 May 2027`, `R3: Maybe 17 May instead`) → **Analyze request** → **Continue to Resolve**.
- **Show:** Side-by-side conflict quotes (`tentative_change`), dependent task marked **Suspended** (never silently overwritten!), and conflict promoted to question `#1`.
- **Action:** Click **Approve** on `Pages & Sitemap` (`Home, Menu, Contact`).
- **Show:** The amber `NEEDS_HUMAN_APPROVAL` dialog blocks silent auto-approval until you click **I verified the evidence — approve**.

## `2:20 – 2:45` | Stage 4: Separate Exports & Technical Drawer
- **Action:** Click **Continue to Export**.
- **Show:** Strictly separate **Approved Checklist**, **Explicit Exclusions**, **Pending Decisions**, and two distinct copy buttons (**Copy Approved Brief** and **Copy Open Questions** — mention manual pre-selected fallback modal when clipboard access is blocked).
- **Action:** Open **Technical details** drawer (then press `Escape` to show keyboard focus return).
- **Show:** Mode, `/health` status, fallback reasons, offset unit (`unicode_code_point`), and millisecond latency.

## `2:45 – 3:00` | Verified Numbers & Honest Caveats
- **Say:** *"The rules-only path runs without hosted model weights. The current verification snapshot has 124/124 backend tests, 34/34 frontend tests, 38/38 local Chromium assertions, and a 5/5-suite live smoke check. The held-out evaluation and blind freelancer trial remain future work."*

## Finals Release Quick Cues (`e1038ca`)

- **Stage 1:** Load one of the three scenario cards. Show editable-only voice dictation and the calm non-Latin script notice; explain that the current audit path is English and offsets use `unicode_code_point`.
- **Stages 2–3:** Click evidence to show the quote pulse and source pill. Use the Readiness Meter and question priority/reason tags, then run R2 → R3 → R4 → explicit approval citing R4 → Delete R4. Point to the reply change-summary strip as the conflict opens, clears, and reopens.
- **Scope guard:** Click **Try breaking the scope guard**. Show live `POST /check` returning `UNAPPROVED_SCOPE_ADDITION`, with the addition still Proposed/Blocked.
- **Stage 4:** Show separate Approved Brief and Open Questions copy buttons, the print sign-off preview, approved `.md` download, local `.briefready.json` save/load, and WhatsApp/Email drafts for Open Questions only. BriefReady never sends those messages.
- **Health disclosure:** State that the live Render service is rules-only (`rules_ready: true`, `ml_available: false`, `ollama_reachable: false`); Ollama weights are not hosted there.
