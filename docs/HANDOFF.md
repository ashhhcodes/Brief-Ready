# BriefReady — Live Session Handoff

> Update this file before switching between **Google Antigravity** and **OpenAI Codex** or handing off between teammates.
> Never run two agent tools simultaneously on the same working tree.

## 1 January 2027 | Backend release candidate

- Codex updated backend/app/engine, backend/app/ml, the launcher, tests and evaluation tools. See [setup and limitations](BACKEND_RELEASE.md). The HTTP contract, UI, original evaluation fixtures and question library are unchanged. See the [README](../README.md) and [research review](RESEARCH.md). Deployment remains separate.
- Core and ML environments each passed 121 tests with two dependency deprecation warnings. Live HTTP tests passed in both profiles. Synthetic checks passed 36/36 scope variants, 100 supported edits and 100 changed controls. The optional approval preview is Python-only.
- All three modes recovered 35/35 labelled fields and 38/39 critical gaps in the first three questions on 15 dev briefs. Conflict recall and exact span validity were 100%. No fixture-defined unsupported tasks. No fresh held-out run. Development cases informed rule changes including readership and decision authority.
- Warm CPU full mode produced one generated question per case. Two secondary calls timed out before adding a 50% timing margin. The rerun had zero reported fallbacks, median 2.59 s and p95 3.58 s. Other questions retained templates by design. No unmatched ML field candidates appeared in this dev set. Independent semantic retrieval probes are in eval/results/release. These checks do not establish human-rated quality.
- Before the demo, confirm frontend revision handling, Unicode highlighting and human approval. Use the full live check on the target laptop. The lightweight profile works without model weights.

## Previous checkpoint
- **Last tool:** Google Antigravity
- **Date:** 2026-12-31
- **Backend / ML / Eval owner:** **Asrar Mulla** (`backend/`, `eval/`, `data/`, Layer B ML/RAG setup & logic improvements)
- **Frontend / Docs / Demo owner:** **Ashish Maurya** (frontend/UI integration against `docs/API_CONTRACT.md`, docs, demo, pitch prep)
- **Active phase:** Clean Layer A checkpoint handed off to Asrar Mulla
- **Baseline commit:** `5abc932` (`chore: initial BriefReady backend Layer A scaffold and docs`)
- **Python verified:** Python `3.11.9` in `.venv` (no `sentence-transformers` or `torch` installed)
- **Lockfile:** `backend/requirements-lock.txt` (24 pinned packages, UTF-8)

## Verification at Checkpoint
- **Tests (`.venv`):** `python -m pytest backend/tests -v` → **25 passed, 0 failed, 2 warnings** (`2.63s`).
  - Known harmless warnings:
    1. `DeprecationWarning` from `fastapi/telemetry/_api.py` (`opentelemetry._logs` deprecated in `1.46.0+`).
    2. `StarletteDeprecationWarning` (`TestClient` + `httpx`; Starlette recommends `httpx2`).
- **Dev eval baseline (`python eval/run_eval.py --split dev --modes rules_only` — 15 dev cases):**
  - `field_recall`: `1.0`
  - `unsupported_tasks`: `0`
  - `critical_gaps_in_top3`: `0.8205` (`32/39`)
  - `conflict_recall`: `1.0`
  - `span_validity`: `1.0`
  - `latency_p50_ms`: `0.402`
  - `latency_p95_ms`: `0.792`
  - `fallback_cases`: `0`

## Prioritized Backlog for Asrar Mulla
1. **`backend/app/engine/brief_builder.py`:** Fix ranking policy — currently sorts strictly by `(tier, FIELD_PRIORITY[field_id])`, which lets unclear low-priority fields (`design_style=11`, `integrations=10`, `goal=7`) outrank missing core fields (`owner=2`, `pages=3`) on `dev-vague-01..03` and `dev-cond-03`.
2. **`backend/app/engine/extractor.py`:** De-overfit paraphrase/dev-phrased regexes (`OWNER_RE`, `VAGUE_TIMELINE_RE`, `GOAL_VAGUE_RE`, `DESIGN_STYLE_VAGUE_RE`, `CONTENT_ASSETS_RE`, `AUDIENCE_RE`, `INTEGRATION_RE`) so Layer A vs Layer B eval lift is real.
3. **`backend/app/ml/matcher.py`:** Handle or warn on inputs exceeding MiniLM's 256-wordpiece `max_seq_length` instead of silently truncating trailing tokens.
4. **`backend/app/ml/generator.py` & `eval/run_eval.py`:** Add Ollama cold-start warmup outside timed latency arrays, switch to a persistent `httpx.Client`, and separate cold vs. warm p50/p95 timing under the `5.0s` timeout.
5. **Model pinning & A/B/C eval:** Pin `all-MiniLM-L6-v2` (HF commit SHA) and `qwen2.5:1.5b-instruct` (Ollama digest) in `docs/REPRODUCIBILITY.md`, benchmark `rules_only` / `rules_ml` / `full` on `--split dev`, freeze thresholds, then run `--split held_out` once.

## Hard Rules for Next Phase
- **Keep `held_out` frozen** — do NOT read, tune against, or evaluate `--split held_out` until thresholds are locked on `dev`.
- **Keep `docs/API_CONTRACT.md` as the source of truth** between backend and frontend; explicitly flag any breaking schema changes before changing response shapes.
- Keep all client text stateless and unlogged; never persist messages or raw request bodies.
- Keep `frontend/` untouched during backend-only work.

## Quick-Start (Fresh Machine)
```powershell
git clone <repo-url>
cd Brief-Ready
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r backend/requirements-lock.txt
python -m pytest backend/tests -v
python eval/run_eval.py --split dev --modes rules_only
```
*(Optional: start the API locally with `uvicorn backend.app.main:app --reload --port 8000`.)*

## Open Blockers / Notes
- `sentence-transformers` is intentionally not installed in the checkpoint `.venv` (`rules_only` runs 100% offline).
- `ollama` executable must be installed and running locally with `qwen2.5:1.5b-instruct` pulled when benchmarking `full` mode.
- Exact model snapshot SHA and Ollama digest are still placeholders in `docs/REPRODUCIBILITY.md` until Step 5 above.
- Keep `frontend/` clean until frontend integration begins.

## Files Created / Touched at Baseline (`5abc932`)
- `AGENTS.md`, `.gitignore`, `README.md`, `.codex/README.md`
- `docs/API_CONTRACT.md`, `docs/HANDOFF.md`, `docs/PROGRESS.md`, `docs/REPRODUCIBILITY.md`
- `docs/team/architect.md`, `docs/team/rules_engineer.md`, `docs/team/ml_rag_engineer.md`, `docs/team/qa_eval_engineer.md`, `docs/team/scribe_pm.md`
- `frontend/.gitkeep`
- `data/templates.json`, `data/question_examples.json`, `data/eval/README.md`, `data/eval/eval_spec.json`
- `backend/requirements.txt`, `backend/requirements-lock.txt`, `backend/app/__init__.py`, `backend/app/main.py`, `backend/app/config.py`, `backend/app/schemas.py`
- `backend/app/engine/__init__.py`, `clause_splitter.py`, `extractor.py`, `conflicts.py`, `verifier.py`, `brief_builder.py`, `pipeline.py`
- `backend/app/ml/__init__.py`, `matcher.py`, `retriever.py`, `generator.py`
- `backend/tests/test_api.py`, `test_spans_and_unicode.py`, `test_conflicts_and_revisions.py`, `test_check_scope_guard.py`, `test_ml_fallback.py`
- `eval/run_eval.py`

## 2027-01-01 | Finals reliability checks

- Backend (app/config.py, engine intent, extractor, brief_builder, pipeline, conflicts, verifier and tests/test_decision_replay.py). Preserve budget bounds and explicit sign-off criteria. Route reference clauses and unmatched statements to manual review. Require both citations for a short inclusion reply. Reopen disputed budgets and features. Existing response shapes, with optional field IDs manual_review and acceptance_criteria.
- Frontend (App, TopBar, Stage1Paste, Stage2Review, Stage4Export, API service and types, useBriefStore and connection tests). Share startup checks, retry temporary outages for up to 90 seconds and retry analysis once. Keep editing available. Block approval and export of outdated reviews. Keep unverified drafts separate from approved copy.
- Local Python 3.12 tests: 145 passed, 0 failed, two dependency warnings. Frontend: 38 passed, 0 failed, production build passed. Chromium against the local API recovered from simulated first /health and /review HTTP 502 responses. Appending a short contact-form acceptance produced two citations, passed /check and reached export with one explicitly approved item.
- Rules-only dev (15 cases): 38/39 critical gaps in top three, field and conflict recall 1.0, valid spans 1.0, zero unsupported tasks. Contrast replay 36/36. Scope replay accepted 100 valid items and blocked 100 edits. These are synthetic checks. Held-out data untouched. No live model or hosted deployment retest.
- Next after release approval: verify a cold start against the hosted backend and test new client messages with a human reviewer. The retry logic cannot prevent hosting sleep. English rules can still miss mixed intent.
