# BriefReady Roadmap (Post-Hackathon)

## Completed on `feat/frontend` (Pre-Deployment)
- **CORS environment configuration:** `backend/app/config.py` now reads optional comma-separated `BRIEFREADY_ALLOWED_ORIGINS` (stripping whitespace/trailing slashes, ignoring empties and `*`), falling back to localhost/127.0.0.1 (`5173`, `4173`) when unset or empty. Set `BRIEFREADY_ALLOWED_ORIGINS=https://<your-app>.vercel.app` on Render/Railway.

## Near-Term (Next 2–4 Weeks)
1. **Expose HTTP receipt preview:** Promote the existing Python-only receipt verification preview in `backend/app/engine/gateway.py` into an explicit versioned endpoint in `docs/API_CONTRACT.md` so reviewers can verify signed-off approval snapshots in the browser.
2. **Blind 3-freelancer trial:** Evaluate BriefReady against manual review on realistic client threads, measuring time saved, question helpfulness ratings, and missed-ambiguity rate.
3. **Fresh held-out evaluation:** Author and freeze a brand-new unseen held-out benchmark split (separate from `dev` and `data/eval/`) and run a single locked A/B/C comparison.

## Medium-Term
4. **PDF & formatted client export:** Add printable/PDF brief export alongside existing Copy, `.md`, and `.json` exports while preserving the strict Approved vs. Excluded vs. Pending separation.
5. **Hindi–English (Hinglish) brief support:** Expand clause splitting, negation/condition cues, and multilingual embeddings so Indian freelancers working with bilingual WhatsApp/email client threads get accurate span-grounded extraction.
6. **Unmatched paraphrase dataset:** Add genuinely paraphrased unseen briefs so `rules_ml` exercises `all-MiniLM-L6-v2` matching beyond deterministic rules (addressing the `ml_candidates = 0` caveat on the current 15 dev cases).

## Phase 2: Native Multilingual Parsing

The shipped API already defines `offset_unit: "unicode_code_point"`, which provides a stable basis for multilingual source spans. Phase 2 can extend clause splitting, negation and condition handling, and field extraction to native multilingual parsing instead of relying on English-only rules or translation. Candidate follow-on work includes optional hosted/local model ensembles behind explicit privacy and fallback controls, plus team workspaces for shared review and handoff. These are roadmap items, not current product capabilities.
