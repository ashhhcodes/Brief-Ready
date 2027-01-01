# BriefReady — Progress Log (Team Sync & Round 2 Evidence)

> Format: short, dated, factual milestones with exact verification results. Never record unverified or fabricated metrics.

## 1 January 2027 | Backend release candidate

- Codex updated backend/app/engine, backend/app/ml, the launcher, tests and evaluation tools. See [setup and limitations](BACKEND_RELEASE.md). The HTTP contract, UI, original evaluation fixtures and question library are unchanged. See the [README](../README.md) and [research review](RESEARCH.md). Deployment remains separate.
- Core and ML environments each passed 121 tests with two dependency deprecation warnings. Live HTTP tests passed in both profiles. Synthetic checks passed 36/36 scope variants, 100 supported edits and 100 changed controls. The optional approval preview is Python-only.
- All three modes recovered 35/35 labelled fields and 38/39 critical gaps in the first three questions on 15 dev briefs. Conflict recall and exact span validity were 100%. No fixture-defined unsupported tasks. No fresh held-out run. Development cases informed rule changes including readership and decision authority.
- Warm CPU full mode produced one generated question per case. Two secondary calls timed out before adding a 50% timing margin. The rerun had zero reported fallbacks, median 2.59 s and p95 3.58 s. Other questions retained templates by design. No unmatched ML field candidates appeared in this dev set. Independent semantic retrieval probes are in eval/results/release. These checks do not establish human-rated quality.
- Before the demo, confirm frontend revision handling, Unicode highlighting and human approval. Use the full live check on the target laptop. The lightweight profile works without model weights.

## 2026-12-31 — Layer A Checkpoint & Backend Handoff to Asrar Mulla
- **Ownership swap:**
  - **Asrar Mulla** now owns `backend/`, `eval/`, `data/`, Layer B ML/RAG setup, and backend logic improvements.
  - **Ashish Maurya** now owns frontend/UI integration against [`docs/API_CONTRACT.md`](API_CONTRACT.md), docs, demo, and pitch prep.
- **Reproducibility:** Added UTF-8 [`backend/requirements-lock.txt`](../backend/requirements-lock.txt) (24 packages, Python `3.11.9`) and recorded key pinned versions in [`docs/REPRODUCIBILITY.md`](REPRODUCIBILITY.md).
- **Handoff readiness:** Updated [`AGENTS.md`](../AGENTS.md), [`README.md`](../README.md), [`docs/HANDOFF.md`](HANDOFF.md), [`docs/API_CONTRACT.md`](API_CONTRACT.md), and `docs/team/` playbooks with fresh-machine quick-start commands, exact prioritized backlog (ranking policy, regex de-overfitting, MiniLM 256-wordpiece guard, Ollama warmup/persistent client, model pinning), and `held_out` freeze rules.
- **Portability:** Removed hardcoded local Windows paths from `docs/HANDOFF.md`. Zero Python logic files modified; `frontend/` untouched; `held_out` untouched.

## 2026-12-31 — Initial Backend & Architecture Scaffold Verified (Ashish Maurya)
- **Status:** Complete (Layer A deterministic backend + optional Layer B ML/RAG wrappers + pytest suite passing).
- **For Asrar Mulla (Frontend):**
  - API contract ready at [`docs/API_CONTRACT.md`](API_CONTRACT.md).
  - Canonical offsets are **Python Unicode code-point `[start, end)`**; copy the TypeScript `codePointsToUtf16Range` / `sliceByCodePoints` helpers verbatim so emojis never shift highlights.
  - Every `/review` and `/check` response echoes `request_id` and `revision` for out-of-order response discarding.
  - `frontend/` left untouched (`frontend/.gitkeep` only).
- **Delivered:**
  - Single-source `AGENTS.md` (Antigravity + Codex collision-free), `.codex/README.md`, `.gitignore`, `README.md`.
  - Team role playbooks under `docs/team/` (loaded on demand) and `docs/REPRODUCIBILITY.md`.
  - FastAPI backend (`GET /health`, `POST /review`, `POST /check`) with non-logging privacy middleware, sanitized 422 responses, and local Vite CORS.
  - Deterministic Layer A engine (clause splitter, negation/condition-aware extractor, conflict & tentative-change suspension graph with `source_index`, exact span & scope-guard verifier, brief/checklist/question builder).
  - Optional lazy Layer B ML/RAG wrappers (`all-MiniLM-L6-v2` cosine + margin gate, NumPy RRF hybrid retriever over 30 team-written examples, Ollama `qwen2.5:1.5b-instruct` structured JSON client with 5.0s hard timeout & template fallback).
  - Fixed fallback templates (`data/templates.json`), 30-example team-written corpus (`data/question_examples.json`), 20-case eval spec (`data/eval/eval_spec.json`, 15 dev / 5 held-out), and `eval/run_eval.py`.
  - Pytest suite under `backend/tests/`.
- **Verification (Python 3.11.9):**
  - `pytest backend/tests -v`: **25 passed, 0 failed, 1 warning** (`0.79s`).
  - `eval/run_eval.py --split dev --modes rules_only` (15 dev cases; `held_out` kept frozen):
    - `field_recall`: `1.0`, `unsupported_tasks`: `0`, `critical_gaps_in_top3`: `0.8205`, `conflict_recall`: `1.0`, `span_validity`: `1.0`, `latency_p50_ms`: `0.402`, `latency_p95_ms`: `0.792`, `fallback_cases`: `0`.
- **Known limits / next step:**
  - `rules_ml` and `full` live-model benchmarks pending `sentence-transformers` install and Ollama `qwen2.5:1.5b-instruct` digest pinning.
  - Default `python` on PATH is `3.12.10` without dependencies; Python 3.11 `.venv` is now configured below.

## 2026-12-31 — Environment, Git Baseline & Dev Diagnostics (Ashish Maurya)
- **Git baseline:** `5abc932` (`chore: initial BriefReady backend Layer A scaffold and docs`) — 40 files tracked (`backend/`, `docs/`, `data/`, `eval/`, `frontend/.gitkeep`); `.venv/`, `__pycache__/`, `.pytest_cache/`, model caches, and `eval/outputs/` / `*.log` verified ignored.
- **Environment:** Python `3.11.9` `.venv` created and `backend/requirements.txt` installed (no `sentence-transformers` / `torch`). `.\.venv\Scripts\python.exe -m pytest backend/tests -v`: **25 passed, 0 failed, 2 warnings** (`2.63s`).
- **`critical_gaps_in_top3` diagnostic (`--split dev` only; `held_out` untouched):**
  - Score: `32/39` (`0.8205`). All 7 misses occur in 4 cases (`dev-vague-01`, `dev-vague-02`, `dev-vague-03`, `dev-cond-03`).
  - Root cause: `brief_builder.py` sorts strictly by `(tier, FIELD_PRIORITY)` where `unclear (tier=1)` always beats `missing (tier=2)`. Low-criticality `unclear` fields (`design_style` fp=11, `integrations` fp=10, `goal` fp=7) displace missing core fields (`owner` fp=2, `pages` fp=3).
  - Overfitting check: flagged specific `dev`-aligned regex terms in `extractor.py` (`OWNER_RE`, `VAGUE_TIMELINE_RE`, `GOAL_VAGUE_RE`, `DESIGN_STYLE_VAGUE_RE`, `CONTENT_ASSETS_RE`, `AUDIENCE_RE`) that currently let `rules_only` absorb paraphrase cases before Layer B is benchmarked.
- **Layer B readiness audit (read-only, no code edits yet):**
  - `matcher.py`: does **not** check/warn on inputs exceeding 256 word pieces (MiniLM default truncation silently drops trailing tokens).
  - `generator.py` / `eval/run_eval.py`: does **not** separate Ollama cold-start warmup from steady-state p50/p95 timing under the `5.0s` timeout.


## 2027-01-01 | Finals reliability checks

- Backend (app/config.py, engine intent, extractor, brief_builder, pipeline, conflicts, verifier and tests/test_decision_replay.py). Preserve budget bounds and explicit sign-off criteria. Route reference clauses and unmatched statements to manual review. Require both citations for a short inclusion reply. Reopen disputed budgets and features. Existing response shapes, with optional field IDs manual_review and acceptance_criteria.
- Frontend (App, TopBar, Stage1Paste, Stage2Review, Stage4Export, API service and types, useBriefStore and connection tests). Share startup checks, retry temporary outages for up to 90 seconds and retry analysis once. Keep editing available. Block approval and export of outdated reviews. Keep unverified drafts separate from approved copy.
- Local Python 3.12 tests: 145 passed, 0 failed, two dependency warnings. Frontend: 38 passed, 0 failed, production build passed. Chromium against the local API recovered from simulated first /health and /review HTTP 502 responses. Appending a short contact-form acceptance produced two citations, passed /check and reached export with one explicitly approved item.
- Rules-only dev (15 cases): 38/39 critical gaps in top three, field and conflict recall 1.0, valid spans 1.0, zero unsupported tasks. Contrast replay 36/36. Scope replay accepted 100 valid items and blocked 100 edits. These are synthetic checks. Held-out data untouched. No live model or hosted deployment retest.
- Next after release approval: verify a cold start against the hosted backend and test new client messages with a human reviewer. The retry logic cannot prevent hosting sleep. English rules can still miss mixed intent.
