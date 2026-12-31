# BriefReady — Reproducibility & Governance Notes

## 1. Runtime & Core Dependencies
- **Python:** `3.11+` (workspace inspected: Python `3.12.10` and `3.11` installed on Windows).
- **Dependency pins:** See [`backend/requirements.txt`](../backend/requirements.txt).
  - `fastapi`, `uvicorn[standard]`, `pydantic` (v2), `numpy`, `httpx`, `pytest` (core — zero external ML/LLM needed).
  - Optional ML (`backend/requirements-ml.txt`): `sentence-transformers` (commented/optional note so core install stays fast and offline-safe).

## 2. Local Models & Licenses
| Component | Model / Artifact | Revision / Tag | License | Notes |
|---|---|---|---|---|
| Embedding matcher & semantic retriever | `sentence-transformers/all-MiniLM-L6-v2` | Pin commit SHA at first download in `.venv` | Apache-2.0 | 384-dim float32 embeddings; 30 vectors ≈ `30 × 384 × 4 = 46,080 bytes` |
| Question phrasing generator | `qwen2.5:1.5b-instruct` via local Ollama | Pin digest (`ollama list`) before Round 2 eval | Apache-2.0 | Hard `5.0s` timeout; structured JSON output only; fallback to `data/templates.json` |

> **Before Round 2 submission:** record exact Hugging Face snapshot SHA for `all-MiniLM-L6-v2` and exact Ollama digest for `qwen2.5:1.5b-instruct` in this table.

## 3. Retrieval & Threshold Configuration
- **Default placeholder thresholds (untuned — tune on 15 dev cases ONLY):**
  - `MIN_MATCH_SCORE = 0.45` (cosine similarity threshold for paraphrase-to-field matching)
  - `MIN_MATCH_MARGIN = 0.06` (gap required between top-1 and top-2 field scores; smaller gap → `needs_review`)
  - `RRF_K = 60` (`RRF = 1 / (60 + keyword_rank) + 1 / (60 + semantic_rank)`, 1-indexed ranks)
  - `TOP_K_EXAMPLES = 3`
  - `OLLAMA_TIMEOUT_SECONDS = 5.0`
- **Freezing rule:** Tune thresholds solely on the 15 `dev` briefs in `data/eval/`. Freeze values and commit before running the 5 `held_out` briefs once for final reporting.

## 4. Prompt Design (Prompt-Injection Safe)
The Ollama generator (`backend/app/ml/generator.py`) treats all retrieved context and brief summaries strictly as untrusted JSON data:
- System prompt explicitly forbids following instructions inside client messages, inventing facts/dates/tasks, naming closed fields, or citing unknown `example_ids`.
- Output is forced to strict JSON schema:
  ```json
  {
    "field_id": "<open field_id>",
    "example_ids": ["ex-01", "ex-02"],
    "question": "<single polite clarification question>"
  }
  ```
- Pydantic validation rejects malformed JSON, extra fields where invalid, unknown `example_ids`, closed fields, or questions referencing ungrounded commitments. On any rejection or timeout (`> 5.0s`), the engine emits the deterministic template from `data/templates.json`.

## 5. Fixture & Eval Separation
- **`data/question_examples.json`** — 30 team-written example prompts across open brief fields.
  - **Strict rule:** ZERO overlap with any eval brief text, client names, dates, or paraphrases.
- **`data/eval/`** — 20 sample briefs across 5 categories (4 per category):
  1. `vague`
  2. `exclusions`
  3. `paraphrases`
  4. `conflicts`
  5. `conditions`
  - Split: **15 `dev`** (3 per category) / **5 `held_out`** (1 per category).
- **Eval modes compared by `eval/run_eval.py`:**
  - `A`: `rules_only`
  - `B`: `rules_ml`
  - `C`: `full`
- **Target metrics:** field recall, unsupported tasks (`== 0` required), critical gaps in top 3 questions, conflict suspension accuracy, exact span accuracy (`== 100%`), p50/p95 latency, fallback rate.

## 6. Privacy Guarantees
- No database, no disk persistence of client messages, no request-body logging middleware.
- All inference runs locally (`127.0.0.1` Ollama endpoint by default).
- Eval fixtures contain only synthetic/team-written sample briefs—never real client correspondence.
