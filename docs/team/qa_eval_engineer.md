# Role Playbook: QA & Evaluation Engineer

Load on demand when editing `backend/tests/`, `data/eval/`, or `eval/run_eval.py`.

## Pytest Matrix
| Test File | What It Protects |
|---|---|
| `test_api.py` | `/health` non-blocking, `/review` & `/check` schemas, `request_id`/`revision` echo, CORS, no raw body logging, <=5 deduped conflict-first questions |
| `test_spans_and_unicode.py` | Exact `source[start:end] == quote`, emojis before/inside/after quotes, repeated identical quotes by offset, `missing` fields strictly `null` |
| `test_conflicts_and_revisions.py` | R2 confirmed date vs R3 tentative date kept side by side, dependent task `suspended`, `source_index` links, negation & condition attachment |
| `test_check_scope_guard.py` | Blocks `"Build a contact form"` when `"Contact"` only names a page, blocks excluded scope, blocks stale revisions, blocks open conflicts, blocks tampered spans |
| `test_ml_fallback.py` | `rules_only` offline, `full` timeout/error/malformed JSON/unknown `example_ids`/closed field fallback to templates, close top-2 MiniLM margin → `needs_review`, RRF math verification |

## Release Blockers (Must Stay True)
1. **Unsupported tasks = 0** (no invented commitments, no assumptions promoted to tasks).
2. **Span integrity = 100%** (`source[start:end] == quote` for every non-`missing` record; `null` for every `missing` record).
3. **Tentative change safety = 100%** (R3 `"Maybe ..."` never overwrites confirmed R2 date).
4. **Offline resilience = 100%** (all tests pass with Ollama stopped and without `sentence-transformers` installed).
5. **Privacy = 100%** (request bodies / client texts never written to logs or disk).

## A/B/C Evaluation Protocol
- Modes: `A = rules_only`, `B = rules_ml`, `C = full`.
- Dataset: 20 synthetic briefs (4 per category: `vague`, `exclusions`, `paraphrases`, `conflicts`, `conditions`).
  - `15 dev` (3/category): used for threshold tuning (`MIN_MATCH_SCORE`, `MIN_MATCH_MARGIN`).
  - `5 held_out` (1/category): frozen, run once after tuning stops.
- **No overlap allowed** with `data/question_examples.json`.
- Metrics reported per mode: field recall, unsupported task count, critical gaps in top 3 questions, conflict suspension rate, span validity rate, p50/p95 latency (ms), fallback count.
