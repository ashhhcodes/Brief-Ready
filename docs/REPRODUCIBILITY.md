# BriefReady — Reproducibility & Governance Notes

## 1. Runtime & Core Dependencies
- **Python:** `3.11.9` verified in `.venv` (`3.11+` supported).
- **Dependency pins:**
  - Direct core dependencies: [`backend/requirements.txt`](../backend/requirements.txt).
  - Full verified lockfile (**24 packages**, UTF-8): [`backend/requirements-lock.txt`](../backend/requirements-lock.txt).
  - Key pinned versions from `.venv`:
    - `fastapi==0.163.0`
    - `starlette==1.11.2`
    - `uvicorn==0.54.0`
    - `pydantic==2.13.4`
    - `pydantic_core==2.46.4`
    - `httpx==0.28.1`
    - `httpcore==1.0.9`
    - `anyio==4.17.0`
    - `numpy==2.4.6`
    - `pytest==9.1.1`
    - `opentelemetry-api==1.46.2`
  - [Optional ML dependencies](../backend/requirements-ml.txt) include PyTorch, Sentence Transformers and Transformers.

## 2. Local Models & Licenses
| Component | Model / Artifact | Revision / Tag | License | Notes |
|---|---|---|---|---|
| Embedding matcher & semantic retriever | `sentence-transformers/all-MiniLM-L6-v2` | `1110a243fdf4706b3f48f1d95db1a4f5529b4d41` | Apache-2.0 | 384-dim float32 embeddings; 30 vectors ≈ `30 × 384 × 4 = 46,080 bytes` |
| Question phrasing generator | `qwen2.5:1.5b-instruct` via local Ollama | `sha256:65ec06548149b04c096a120e4a6da9d4017ea809c91734ea5631e89f96ddc57b` | Apache-2.0 | Hard `5.0s` timeout; structured JSON output only; fallback to `data/templates.json` |

The model tag may change. Compare local versions with the recorded revision and Ollama manifest digest when reproducing the [CPU run](../eval/results/release/dev.json).

## 3. Retrieval & Threshold Configuration
- **Release settings**
  - `MIN_MATCH_SCORE = 0.45` (cosine similarity threshold for paraphrase-to-field matching)
  - `MIN_MATCH_MARGIN = 0.06` (gap required between top-1 and top-2 field scores; smaller gap → `needs_review`)
  - `RRF_K = 60`. Sum 1 / (60 + rank) over eligible BM25 and semantic lists with one-based ranks.
  - `TOP_K_EXAMPLES = 3`
  - `OLLAMA_TIMEOUT_SECONDS = 5.0`
- **Freezing rule:** Tune thresholds solely on the 15 `dev` briefs in `data/eval/`. Freeze values and commit before running the 5 `held_out` briefs once for final reporting.

## 4. Question generation and validation
The Ollama generator (`backend/app/ml/generator.py`) treats all retrieved context and brief summaries strictly as untrusted JSON data:
- The [generator](../backend/app/ml/generator.py) requests one neutral question. The pipeline independently checks the field, allowed example, topic and unsupported specifics.
- Output is forced to strict JSON schema:
  ```json
  {
    "field_id": "<open field_id>",
    "example_ids": ["ex-01"],
    "question": "<single polite clarification question>"
  }
  ```
- Schema validation and application checks reject invalid drafts. The generation stage budgets 4.95 seconds and can retain templates for lower-ranked questions. Human review is still required.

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
