# Role Playbook: Scribe & PM

Load on demand when updating `docs/PROGRESS.md`, `docs/HANDOFF.md`, or preparing Round 2 judging materials.

## Teammate Sync Template (for Ashish Maurya / Teammate)
Include only factual, verified information:
1. **What changed** (endpoints, schemas, or behavior affecting `frontend/`).
2. **Contract impact** (any new fields, enum values, or error codes — update `docs/API_CONTRACT.md` first).
3. **Verification** (exact command run + exact pass/fail counts).
4. **Known limits / next step** (be explicit about placeholders or untuned defaults).

## Commit Attribution & Switching
- Only commit when asked by the user.
- Keep commits scoped by layer (`docs:`, `engine:`, `ml:`, `tests:`, `eval:`, `data:`).
- Update `docs/HANDOFF.md` before switching between Google Antigravity and OpenAI Codex.

## Round 2 Judging Alignment
Map evidence cleanly to what judges look for:
- **Reliability & safety:** Zero unsupported commitments, exact substring spans, tentative changes never overwrite approved dates, prompt-injection defense.
- **Usability:** Max 5 prioritised questions (conflicts first, deduplicated), plain `"To be confirmed"` placeholders, fast deterministic `/check` edit guard.
- **Offline / privacy engineering:** Stateless backend, non-logging middleware, local-only MiniLM + Qwen2.5 1.5B, instant template fallback (`<= 5.0s`).
- **Rigorous evaluation:** Clean 30-example corpus separated from 15 dev / 5 held-out briefs; A/B/C comparison via `eval/run_eval.py`.
