# Role Playbook: ML & Local RAG Engineer (Layer B)

Load on demand when editing `matcher.py`, `retriever.py`, `generator.py`, or `data/question_examples.json`.

## Lazy Loading Guarantee
- Core API import and `GET /health` must **never** import `torch`, `sentence_transformers`, or load weights.
- Only initialize `SentenceTransformer("all-MiniLM-L6-v2")` when a request asks for `mode` in `{"rules_ml", "full"}`.
- Wrap optional imports in clean `try/except` and report `ml_available` / `ml_fallback_reason` instead of crashing.

## Paraphrase-to-Field Matcher (`matcher.py`)
- Model: `all-MiniLM-L6-v2` (384-dim L2-normalized float32 embeddings).
- Score each unmatched/ambiguous clause against canonical field prototype descriptions using cosine similarity (dot product of normalized vectors).
- Configurable gates in `config.py`:
  - `min_score` (placeholder default: `0.45`): below this → do not match (leave as `needs_review` / manual classification).
  - `min_margin` (placeholder default: `0.06`): if `top1_score - top2_score < min_margin` → attach `needs_review: true` and never promote to `confirmed`.
- Never overwrite deterministic Layer A `excluded` or `confirmed` evidence.

## NumPy Hybrid RRF Retriever (`retriever.py`)
- Corpus: `data/question_examples.json` (30 team-written examples, strictly zero eval overlap).
- 30 × 384 float32 matrix = `46,080` bytes → direct NumPy scan is sub-millisecond (no vector DB needed).
- Steps:
  1. Filter eligible prompts strictly to the target **open** `field_id` (`missing` or `unclear` or open conflict).
  2. Compute 1-indexed `keyword_rank` (token overlap / IDF-like scoring over example text + tags).
  3. Compute 1-indexed `semantic_rank` (cosine similarity with cached MiniLM embeddings when available; falls back cleanly to keyword-only when ML unavailable).
  4. Combine with Reciprocal Rank Fusion: `RRF = 1 / (60 + keyword_rank) + 1 / (60 + semantic_rank)` (when semantic unavailable, rank by keyword term alone and mark fallback).
  5. Return top `3` examples. On weak retrieval (`best_keyword_hits == 0` and semantic below threshold), emit a neutral manual-classification prompt — never add a task.

## Ollama Structured Generator (`generator.py`)
- Model: `qwen2.5:1.5b-instruct` at `http://127.0.0.1:11434/api/chat` (or `/api/generate`).
- Hard **5.0s** timeout via `httpx.Client(timeout=5.0)`.
- Request JSON format enforcing:
  - `field_id`: must match the requested **open** `field_id` (reject closed fields).
  - `example_ids`: subset of the retrieved eligible `example_ids` (reject unknown IDs).
  - `question`: non-empty single clarification question, no invented dates/tasks/commitments.
- Treat client text as untrusted JSON data (prompt-injection defense: strip control directives, explicit system boundary, validate output independently of prompt).
- On timeout, network error, HTTP error, malformed JSON, or Pydantic validation error: fall back immediately to `data/templates.json[field_id]` and record `llm_fallback_reason`.
