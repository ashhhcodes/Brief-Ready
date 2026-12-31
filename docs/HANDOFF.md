# BriefReady — Live Session Handoff

> Update this file before switching between **Google Antigravity** and **OpenAI Codex**.
> Never run both tools simultaneously on `d:\Brief-Ready`.

## Current State
- **Last tool:** Google Antigravity
- **Date:** 2026-12-31
- **Owner:** Ashish Maurya (Backend / ML / Validation / Eval)
- **Active phase:** Initial repo scaffold + Layer A deterministic rules engine + Layer B lazy ML/RAG wrappers + tests complete and verified
- **Python verified:** Python `3.11.9` (`C:\Users\Ashish Maurya\AppData\Local\Programs\Python\Python311\python.exe`) — note default `python` on PATH is `3.12.10` without deps installed yet
- **Git status:** Repository not yet initialized (`git init` not run — user did not request committing yet)

## Completed This Session
- Created collision-free single-source [`AGENTS.md`](../AGENTS.md), [`.codex/README.md`](../.codex/README.md), [`.gitignore`](../.gitignore), [`README.md`](../README.md).
- Created [`docs/API_CONTRACT.md`](API_CONTRACT.md) (exact `/health`, `/review`, `/check` schemas + Python Unicode code-point ↔ JS UTF-16 conversion helpers + sample payloads).
- Created [`docs/REPRODUCIBILITY.md`](REPRODUCIBILITY.md) and on-demand playbooks under `docs/team/` (`architect.md`, `rules_engineer.md`, `ml_rag_engineer.md`, `qa_eval_engineer.md`, `scribe_pm.md`).
- Left `frontend/` untouched with placeholder [`frontend/.gitkeep`](../frontend/.gitkeep).
- Created `data/templates.json`, `data/question_examples.json` (30 team-written examples, zero eval overlap), `data/eval/README.md`, and `data/eval/eval_spec.json` (15 dev / 5 held-out across 5 categories).
- Implemented FastAPI app (`backend/app/main.py`, `config.py`, `schemas.py`) with stateless design, CORS for local Vite dev, metadata-only logging middleware, and sanitized 422 handler.
- Implemented Layer A engine (`clause_splitter.py`, `extractor.py`, `conflicts.py`, `verifier.py`, `brief_builder.py`, `pipeline.py`).
- Implemented optional lazy Layer B (`matcher.py`, `retriever.py`, `generator.py`) with NumPy RRF, MiniLM margin gating, and Ollama `qwen2.5:1.5b-instruct` 5.0s timeout + strict Pydantic validation + template fallback.
- Fixed case-sensitivity bug in `OWNER_RE` (`backend/app/engine/extractor.py`) caught by `test_direct_owner_contradiction_detected`.
- Created 5 pytest modules (`backend/tests/`) and A/B/C harness (`eval/run_eval.py`).

## Verification (Exact Output — 2026-12-31)
- Command: `C:\Users\Ashish Maurya\AppData\Local\Programs\Python\Python311\python.exe -m pytest backend/tests -v`
  - Result: **25 passed, 0 failed, 1 warning** (`StarletteDeprecationWarning` on `TestClient` + `httpx`) in `0.79s`.
- Command: `C:\Users\Ashish Maurya\AppData\Local\Programs\Python\Python311\python.exe eval/run_eval.py --split dev --modes rules_only`
  - `case_count`: `15` (`held_out` NOT run — kept frozen)
  - `field_recall`: `1.0`
  - `unsupported_tasks`: `0`
  - `critical_gaps_in_top3`: `0.8205`
  - `conflict_recall`: `1.0`
  - `span_validity`: `1.0`
  - `latency_p50_ms`: `0.402`
  - `latency_p95_ms`: `0.792`
  - `fallback_cases`: `0`

## Next Recommended Tasks
1. Create a local `.venv` (Python 3.11) and run `pip install -r backend/requirements.txt` so `python` on PATH matches pinned versions.
2. Initialize git (`git init`) and make the initial commit when ready.
3. Expand/review `data/question_examples.json` and `data/eval/eval_spec.json` (ensure stricter paraphrase phrasing that tests Layer B MiniLM lift over Layer A).
4. Note: `OWNER_RE` matches `"Owner is actually Vikram now."` cleanly as a conflict; consider refining `kind` if `"actually"` should distinguish `direct_contradiction` vs `tentative_change`.
5. Install `sentence-transformers` and verify local Ollama `qwen2.5:1.5b-instruct` (`ollama.exe` is already present at `C:\Users\Ashish Maurya\AppData\Local\Programs\Ollama\ollama.exe`) to run A/B/C comparison on `--split dev`, freeze thresholds, then run `--split held_out` once.
6. Share `docs/API_CONTRACT.md` with Asrar Mulla for frontend integration.

## Open Blockers / Decisions
- `sentence-transformers` is not currently installed in Python 3.11 (Layer B cleanly falls back offline).
- Record exact Hugging Face snapshot SHA for `all-MiniLM-L6-v2` and Ollama digest for `qwen2.5:1.5b-instruct` in `docs/REPRODUCIBILITY.md` once pulled/tested.
- Keep `frontend/` untouched until Asrar pushes the React + TypeScript + Vite app.

## Files Created / Touched
- `AGENTS.md`, `.gitignore`, `README.md`, `.codex/README.md`
- `docs/API_CONTRACT.md`, `docs/HANDOFF.md`, `docs/PROGRESS.md`, `docs/REPRODUCIBILITY.md`
- `docs/team/architect.md`, `docs/team/rules_engineer.md`, `docs/team/ml_rag_engineer.md`, `docs/team/qa_eval_engineer.md`, `docs/team/scribe_pm.md`
- `frontend/.gitkeep`
- `data/templates.json`, `data/question_examples.json`, `data/eval/README.md`, `data/eval/eval_spec.json`
- `backend/requirements.txt`, `backend/app/__init__.py`, `backend/app/main.py`, `backend/app/config.py`, `backend/app/schemas.py`
- `backend/app/engine/__init__.py`, `clause_splitter.py`, `extractor.py`, `conflicts.py`, `verifier.py`, `brief_builder.py`, `pipeline.py`
- `backend/app/ml/__init__.py`, `matcher.py`, `retriever.py`, `generator.py`
- `backend/tests/test_api.py`, `test_spans_and_unicode.py`, `test_conflicts_and_revisions.py`, `test_check_scope_guard.py`, `test_ml_fallback.py`
- `eval/run_eval.py`
