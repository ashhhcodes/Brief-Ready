# BriefReady Privacy & Data Handling

BriefReady is built for confidential client project inquiries. It minimizes data exposure by design across both browser and server.

## 1. Stateless Frontend (Tab Memory Only)
- All pasted client messages, follow-up replies, edits, and approvals live solely inside Zustand in-memory store (`frontend/src/store/useBriefStore.ts`).
- The frontend **does not** write client text to `localStorage`, `sessionStorage`, IndexedDB, cookies, or third-party analytics.
- Refreshing or closing the browser tab clears the session completely.

## 2. Stateless Backend (`backend/app/main.py`)
- No database, ORM, file cache, or message queue persists client requests or replies.
- HTTP middleware logs **metadata only**: `method`, `path`, `status`, and `duration_ms`. Request bodies, query parameters, and client text are never logged.
- Uvicorn is launched with `access_log=False` via `backend/launch.py`.
- FastAPI `RequestValidationError` (`422`) handlers strip raw `input` values before returning error details so client text is never echoed back or leaked to logs.

## 3. Local vs. Hosted Inference Path
- **Local mode (default demo setup):** Layer A runs deterministically inside the FastAPI process. Optional Layer B (`all-MiniLM-L6-v2` and Ollama `qwen2.5:1.5b-instruct`) runs exclusively on `127.0.0.1` with zero outbound client-data transmission.
- **Hosted deployment (if deployed for public judging):** Set `BRIEFREADY_RULES_ONLY=1` so the hosted backend runs deterministic Layer A only (no external LLM API calls, no third-party inference providers). Client messages transit HTTPS directly between the browser and the API host purely for stateless request/response evaluation.

## 4. Prompt-Injection & Output Safety
- Pasted client text is treated strictly as untrusted data inside JSON blocks when passed to the optional local generator (`backend/app/ml/generator.py`).
- The application **cannot** send emails/messages to clients and **cannot** auto-approve tasks. All commitments require explicit human reviewer confirmation.

## 5. Demo & Evaluation Data
- All examples in `frontend/src/data/examples.ts`, `data/question_examples.json`, and `data/eval/eval_spec.json` are synthetic, team-written briefs — never real client correspondence.
