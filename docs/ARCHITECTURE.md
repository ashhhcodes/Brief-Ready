# BriefReady Architecture

BriefReady separates deterministic evidence verification (**Layer A**), optional local inference (**Layer B**), and a stateless React review interface (**Frontend**).

```text
Reviewer in browser
  -> React 18 / TypeScript / Vite / Zustand (tab memory only)
  -> Stateless FastAPI API
       GET /health
       POST /review (request_id, revision, mode)
       POST /check (edited items and evidence)

Layer A — deterministic core, offline with zero ML
  clause_splitter.py -> extractor.py -> decisions.py and conflicts.py
  -> brief_builder.py (up to five prioritized questions)
  verifier.py checks spans, conflicts, scope, and revisions

Layer B — optional lazy local inference
  matcher.py (MiniLM cosine and margin gate)
  retriever.py (state-filtered BM25 + MiniLM RRF, k=60)
  generator.py (local Ollama JSON output, timeout and validation)
  failures and timeouts fall back to deterministic question templates
```

## Key Design Decisions

### 1. Layer A — Deterministic Rules Engine (`backend/app/engine/`)
- Always enabled, runs 100% offline with zero ML weights or network access.
- Preserves raw client wording untouched before computing spans.
- Keeps negation (`no`, `not`, `without`, `don't`) and conditions/uncertainty (`if`, `maybe`, `might`) attached to their verb/object.
- `decisions.py` derives the active decision view without mutating original evidence history. Tentative changes never overwrite confirmed values; dependent tasks are marked `suspended`.
- `verifier.py` powers `POST /check` with zero ML/LLM calls: verifies exact substring offsets, rejects stale revisions, blocks open conflicts and excluded scope, and catches unapproved functional scope additions (such as adding `"Build a contact form"` when the client only named a `"Contact"` page).
- `gateway.py` provides an optional Python-only approval receipt preview (demonstrated by `eval/approval_replay.py`; not exposed over HTTP).

### 2. Layer B — Optional Lazy Local Inference (`backend/app/ml/`)
- Never imported at server startup or during `GET /health`.
- **`matcher.py`:** `sentence-transformers/all-MiniLM-L6-v2` (384-dim embeddings, pinned SHA `1110a243fdf4706b3f48f1d95db1a4f5529b4d41`) scores unmatched clauses against field prototypes with `MIN_MATCH_SCORE = 0.45` and `MIN_MATCH_MARGIN = 0.06`. Close top-2 matches route to `needs_review`; suggestions never approve tasks.
- **`retriever.py`:** Filters 30 team-written examples (`data/question_examples.json`) by target open field and decision state, then ranks using BM25 + MiniLM cosine similarity combined with Reciprocal Rank Fusion (`RRF = 1 / (60 + keyword_rank) + 1 / (60 + semantic_rank)`).
- **`generator.py`:** Calls local Ollama `qwen2.5:1.5b-instruct` with strict JSON schema output (`field_id`, `example_ids`, `question`), a `4.95s` generation-stage budget (`5.0s` client timeout), and independent validation against allowed fields, IDs, and unsupported specifics. Any failure or timeout keeps deterministic templates from `data/templates.json`.

### 3. Frontend — 4-Stage Review Flow (`frontend/`)
- React 18, TypeScript, Vite, Tailwind CSS, Lucide React, and Zustand (in-memory only — no `localStorage` or database persistence of client text).
- **Stages:**
  1. **Paste Request** — raw text entry, 3 synthetic demos, privacy note, and rules-only / local-AI toggle driven by `GET /health`.
  2. **Review** — 3-column desktop / stacked mobile layout showing source messages with exact quote highlights, categorized evidence + Proposed edits, and top 5 questions with inline reply and custom task validation.
  3. **Resolve** — revision timeline, side-by-side conflicts, and per-item **Approve** toggle guarded by `POST /check` and an explicit confirmation prompt for `NEEDS_HUMAN_APPROVAL` warnings.
  4. **Export** — strictly separate **Approved Brief** and **Open Questions** copy actions with a pre-selected manual-copy modal fallback if clipboard access is blocked.
- **Background `full` mode upgrade:** renders `rules_only` immediately, then optionally upgrades only validated open question wording for the matching `(request_id, revision)` without overwriting manual edits or closed fields.

### 4. Offset & Stale-Response Contracts
- **Offsets:** The API uses **Python Unicode code-point `[start, end)`** offsets (`0`-indexed, half-open). JavaScript strings use UTF-16 code units, so non-BMP emojis shift JS indices relative to Python. `frontend/src/utils/offsets.ts` converts all ranges strictly by code-point index (never `indexOf`).
- **Stale responses:** Every `POST /review` and `POST /check` echoes `request_id` and `revision`. The Zustand store discards any response that does not match the active `(requestId, revision)`. Editing or deleting a reply bumps `revision` and selectively reopens affected approvals.

See [`API_CONTRACT.md`](API_CONTRACT.md) for exact request/response schemas.
