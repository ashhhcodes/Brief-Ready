# BriefReady — Progress Log (Team Sync & Round 2 Evidence)

> Format: short, dated, factual milestones with exact verification results. Never record unverified or fabricated metrics.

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

