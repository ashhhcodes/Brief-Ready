# BriefReady

BriefReady turns one English-language client website request—plus subsequent client replies (R1, R2, R3...)—into an editable, evidence-backed draft brief, deliverables checklist, and prioritised client questions (max 5, conflicts first, deduplicated).

**Team Winner:**
- **Ashish Maurya** — Backend, ML/RAG, Validation, Eval (`backend/`, `eval/`, `data/`, `docs/API_CONTRACT.md`)
- **Asrar Mulla** — Product, UI, Frontend (`frontend/` — reserved placeholder)

## Repository Layout

```text
Brief-Ready/
├── AGENTS.md                  # Single source of truth for Antigravity & Codex
├── .codex/                    # Reserved for Codex-only config later
├── docs/
│   ├── API_CONTRACT.md        # /health, /review, /check schemas & offset contract
│   ├── HANDOFF.md             # Live session state for tool switching
│   ├── PROGRESS.md            # Teammate progress log for Asrar & Round 2
│   ├── REPRODUCIBILITY.md     # Versions, model revisions, licenses, fixture split
│   └── team/                  # On-demand role playbooks
├── frontend/                  # Reserved for Asrar's React + TS + Vite app
├── data/
│   ├── templates.json         # Fixed fallback questions per field ID
│   ├── question_examples.json # Team-written retrieval corpus (no eval overlap)
│   └── eval/                  # 20-case eval spec (15 dev / 5 held-out)
├── backend/
│   ├── requirements.txt
│   ├── app/
│   │   ├── main.py            # FastAPI app, CORS, non-logging middleware
│   │   ├── config.py          # Thresholds, margins, 5.0s timeout, Ollama config
│   │   ├── schemas.py         # Pydantic v2 models + hard invariants
│   │   ├── engine/            # Layer A deterministic rules & verifier
│   │   └── ml/                # Layer B lazy MiniLM, NumPy RRF, Ollama client
│   └── tests/                 # pytest verification suite
└── eval/
    └── run_eval.py            # A/B/C evaluation harness
```

## Quick Local Setup (Windows PowerShell)

```powershell
# 1. Create and activate a virtual environment
python -m venv .venv
.\.venv\Scripts\Activate.ps1

# 2. Install core backend dependencies (works offline without ML/Ollama)
pip install -r backend/requirements.txt

# 3. (Optional) Install ML dependencies for rules_ml / full modes
#    pip install sentence-transformers torch

# 4. Run the test suite
python -m pytest backend/tests -v

# 5. Start the API server
uvicorn backend.app.main:app --reload --port 8000
```

Visit `http://localhost:8000/docs` for interactive OpenAPI docs or probe `GET http://localhost:8000/health`.

## Modes

| Mode | Dependencies Required | Behavior |
|---|---|---|
| `rules_only` | Core Python + FastAPI + Pydantic + NumPy | 100% deterministic, offline, zero LLM/ML |
| `rules_ml` | + `sentence-transformers` (`all-MiniLM-L6-v2`) | Adds cosine/margin paraphrase matching & semantic RRF |
| `full` | + local `Ollama` with `qwen2.5:1.5b-instruct` | Adds structured JSON question wording (5.0s timeout, template fallback) |

See [AGENTS.md](AGENTS.md) for hard product invariants and [docs/API_CONTRACT.md](docs/API_CONTRACT.md) for exact request/response contracts.
