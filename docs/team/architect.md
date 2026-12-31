# Role Playbook: Architect

Load on demand when changing API contracts, module boundaries, revision logic, or privacy controls.

## System Boundaries
- **Frontend (`frontend/`):** Owned by Ashish Maurya (integration against `docs/API_CONTRACT.md`). Keeps client messages in tab memory only. Calls stateless backend APIs. Discards responses with `response.revision < currentRevision`.
- **Layer A (`backend/app/engine/`):** Deterministic, zero-network, zero-ML core. Must always succeed offline in a few milliseconds.
- **Layer B (`backend/app/ml/`):** Optional, lazy-loaded enhancers (`matcher.py`, `retriever.py`, `generator.py`). Any import error, missing weights, Ollama disconnect, timeout (`>5.0s`), or schema rejection falls back cleanly to Layer A + `data/templates.json`.

## Data Contract Discipline
- All API shapes live in `backend/app/schemas.py` and must match `docs/API_CONTRACT.md`.
- Every `/review` and `/check` response echoes `request_id` and `revision`.
- `span: { start, end }` is always Python Unicode code-point `[start, end)` relative to `source_index` (`0` = original, `1` = R1, `k` = Rk).

## Revision & Dependency Graph
- Each evidence record points to its `source_index`.
- Tasks derived from an evidence record store `source_index` and `evidence_ids`.
- Conflicts between revisions produce `DependencyLink` entries connecting the affected `source_index` to `affected_task_ids`.
- Tentative updates (`maybe`, `might`, `instead`, `?`, `if`) **never** overwrite a previously confirmed value; both quotes remain visible and dependent tasks transition to `suspended`.

## Privacy & Security Review Checklist
- [ ] No SQLite/ORM/file write of client messages anywhere in `backend/app/`.
- [ ] Middleware logs method, path, status, duration only — never request body, query params, or message text.
- [ ] Error handlers strip raw client strings from 422/500 responses where feasible.
- [ ] Ollama URL defaults to `http://127.0.0.1:11434`.
- [ ] Client text is isolated as untrusted data inside JSON blocks in LLM prompts.
