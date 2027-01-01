# BriefReady Disclosures & Attributions

## 1. Software Dependencies
- **Backend core (`backend/requirements-lock.txt`, 24 pinned packages, Python `3.11.9`):** FastAPI `0.163.0`, Starlette `1.11.2`, Uvicorn `0.54.0`, Pydantic `2.13.4`, `pydantic_core 2.46.4`, `httpx 0.28.1`, `httpcore 1.0.9`, `anyio 4.17.0`, NumPy `2.4.6`, `pytest 9.1.1`, `opentelemetry-api 1.46.2`.
- **Backend optional ML (`backend/requirements-ml.txt`):** PyTorch, `sentence-transformers`, `transformers`.
- **Frontend (`frontend/package.json`):** React `18.3.1`, React DOM `18.3.1`, Zustand `5.0.2`, Lucide React `0.469.0`, Vite `6.0.7`, TypeScript `5.7.2`, Tailwind CSS `3.4.17`, Vitest `2.1.8`.

## 2. Local Models & External Services
| Asset | Identifier / Version | License | Runtime |
| --- | --- | --- | --- |
| Sentence embeddings | `sentence-transformers/all-MiniLM-L6-v2` (rev `1110a243fdf4706b3f48f1d95db1a4f5529b4d41`) | Apache-2.0 | Local CPU |
| Question draft generator | `qwen2.5:1.5b-instruct` via Ollama (`sha256:65ec06548149b04c096a120e4a6da9d4017ea809c91734ea5631e89f96ddc57b`) | Apache-2.0 | Local Ollama (`127.0.0.1:11434`) |
| Hosted API / Frontend (optional) | Render / Railway (backend), Vercel (frontend) | Commercial free/standard tiers | No third-party LLM API used |

No external paid LLM APIs (OpenAI, Anthropic, Gemini API, etc.) are called by the BriefReady application at runtime.

## 3. AI Coding Tools Used During Development
- **Google Antigravity** — initial repo architecture, governance docs, Layer A scaffold, lockfile/handoff, `feat/frontend` React/TS/Tailwind/Zustand implementation, Vitest suite, and Round 2 submission docs.
- **OpenAI Codex / ChatGPT** — backend release engineering (PR #1 `499c4ef`), planning, 20-paper research synthesis (`docs/RESEARCH.md`), test expansion, evaluation replays, QA, the R4 conflict fix, frontend UI and WhatsApp/Email handoff polish, the interactive README and SVGs, the Finals frontend features, and this documentation sync. Relevant later history includes `e4d1095`, `7cafdcb` / `7d9b0d9`, `19fefcf` / `d195849` / `6ae1e39`, `0a27f6b` / `7efae79` / `b5adf96` / `188395b` / `07cb269`, and `725daf5` / `2531f12` / `cf7a815` / `e1038ca`.

## 4. Reused Patterns & Architecture Notes
- Standard stateless FastAPI + CORS + metadata-only logging middleware pattern and React/Vite/Tailwind/Zustand SPA structure were adapted from general engineering conventions and AgentShield-style safety-gate boilerplate (no external proprietary code or private datasets copied).
- All example prompts (`data/question_examples.json`), evaluation briefs (`data/eval/eval_spec.json`), and frontend demo examples (`frontend/src/data/examples.ts`) are synthetic and team-authored.

## 5. Academic & Technical References
See [`docs/RESEARCH.md`](RESEARCH.md) for the full 20-paper review and [`README.md`](../README.md) for Round 1 citations (`NaPiRE`, MiniLM model card, Qwen2.5 1.5B model card, Ollama structured outputs).
