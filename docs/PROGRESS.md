# BriefReady — Progress Log (Asrar Sync & Round 2 Evidence)

> Format: short, dated, factual milestones with exact verification results. Never record unverified or fabricated metrics.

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
  - Default `python` on PATH is `3.12.10` without dependencies; set up a Python 3.11 `.venv` locally with `pip install -r backend/requirements.txt`.
