# BriefReady

BriefReady turns an English website request and its follow-up messages into an editable brief, a deliverables checklist and up to five questions for the client. Reviewers can trace each decision back to the words that support it.

> Add search, not a blog. Budget is ₹45,000.

BriefReady puts search on the checklist and records the blog as excluded. If a reviewer changes the budget to ₹4,50,000 while keeping the original citation, the backend blocks that edit. A new client reply can reopen a decision without discarding unrelated work.

## Run the backend

From the repository root with Python 3.11 and an activated virtual environment, run:

```sh
python -m pip install -r backend/requirements-lock.txt
python -m backend.launch --verify
python -m backend.launch --rules-only
```

Open [the interactive API](http://127.0.0.1:8000/docs). Try this body in `POST /review`:

```json
{
  "request_id": "demo-1",
  "revision": 2,
  "original_text": "Add search, not a blog. Budget is ₹45,000.",
  "replies": ["Maybe add a contact form."],
  "mode": "rules_only"
}
```

For local AI, follow the [model setup and live checks](docs/BACKEND_RELEASE.md), start with `python -m backend.launch --warmup` and request `full`. The core installation works without model weights.

## How a review works

| Mode | What it does |
| --- | --- |
| `rules_only` | Extracts exact quotes and offsets, distinguishes exclusions from tentative requests, flags conflicts and ranks open decisions. |
| `rules_ml` | Adds local MiniLM suggestions for unmatched clauses. A suggestion cannot approve a task. |
| `full` | Filters 30 team-written question examples by field and decision state. BM25 and MiniLM rank the candidates. Reciprocal rank fusion combines the rankings, then local Qwen2.5 1.5B drafts eligible questions through Ollama. |

The retrieval collection supplies wording examples. Only the client history can support a commitment. Fixed questions remain available when a draft fails validation or time runs short. The backend keeps no client database and runs inference locally.

| Endpoint | Purpose |
| --- | --- |
| `GET /health` | Check rules readiness and local model availability. |
| `POST /review` | Submit the full message history and receive evidence, open decisions, questions and a checklist. |
| `POST /check` | Validate edited items against evidence, revisions and unresolved conflicts. |

**Approval stays with the reviewer.** A passing check can include a human-approval warning. The optional [approval replay](eval/approval_replay.py) runs in Python only. See the [API contract (`API.md` equivalent)](docs/API_CONTRACT.md) for revision handling and JavaScript offset conversion.

## Documentation

| Document | Purpose |
| --- | --- |
| [`docs/API_CONTRACT.md`](docs/API_CONTRACT.md) | Canonical HTTP contract (`GET /health`, `POST /review`, `POST /check`) and offset helpers (also referenced as `API.md`) |
| [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) | Layer A + optional Layer B + React/Zustand frontend architecture |
| [`docs/EVALUATION.md`](docs/EVALUATION.md) | Verified `499c4ef` dev, scope-pair, retrieval, and warm-CPU metrics with honest caveats |
| [`docs/TESTING.md`](docs/TESTING.md) | Backend, frontend, live smoke-check commands, and manual browser QA checklist |
| [`docs/PRIVACY.md`](docs/PRIVACY.md) | Stateless tab memory, metadata-only logging, sanitized 422s, and local inference |
| [`docs/CONTRIBUTIONS.md`](docs/CONTRIBUTIONS.md) | Verified git-history ownership and remaining pre-submission owners |
| [`docs/DISCLOSURE.md`](docs/DISCLOSURE.md) | Dependencies, pinned model revisions, AI tools, and attributions |
| [`docs/ROADMAP.md`](docs/ROADMAP.md) & [`docs/DEMO.md`](docs/DEMO.md) | Post-hackathon roadmap and 3-minute Round 2 judge demo script |

## Verification

The release passed 121 tests in both the core and ML environments. The team used the 15 development briefs to refine the rules. These results describe that set only.

| Check | Observed result |
| --- | --- |
| [Development evaluation](eval/results/release/dev.json) | All three modes recovered 35/35 labelled fields and surfaced 38/39 critical gaps in the first three questions. Conflict recall and span validity were 100%. |
| [Synthetic edits](eval/results/release/pairs.json) | Accepted 100 supported edits and blocked 100 changed controls. |
| [Feature scope](eval/results/release/contrast.json) | Passed 36/36 variants across six feature pairs. |
| [Retrieval](eval/results/release/retrieval.json) | Filtered hybrid ranking selected the expected first example on 20/20 authored probes. BM25 also scored 20/20. |
| [Warm CPU inference](eval/results/release/dev.json) | Full mode produced one generated question per brief. Median 2.59 s, p95 3.58 s, zero reported timeouts on the final run. Other questions used templates. |

The release did not rerun the held-out set. Human-rated question quality and time saved remain unmeasured. See [reproducibility notes](docs/REPRODUCIBILITY.md) for versions and [release instructions](docs/BACKEND_RELEASE.md) for benchmark commands.

## Research and technical references

The Round 1 presentation cited four sources.

| Source | How it informed BriefReady |
| --- | --- |
| [NaPiRE survey](https://pureadmin.qub.ac.uk/ws/files/90711478/EMSE_D_15_00239_preprint.pdf) | Motivated making incomplete requirements visible before quoting. |
| [Sentence Transformers MiniLM model card](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2) | Guided the choice of local sentence embeddings for field matching and retrieval. |
| [Qwen2.5 1.5B Instruct model card](https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct) | Informed the choice of a small local question generator. |
| [Ollama structured outputs](https://ollama.com/blog/structured-outputs) | Guided JSON output constraints before independent validation. |

During development we reviewed [20 research publications](docs/RESEARCH.md), including the NaPiRE survey. The review maps each source to a design choice, a check and a limitation. The model cards and Ollama guide are technical references outside that count.

## Team Winner

- **Asrar Mulla** handles backend engineering, ML, retrieval, validation and evaluation.
- **Ashish Maurya** handles frontend integration, documentation, demo and presentation.

ChatGPT and Codex assisted with planning, research, code, testing and documentation. See the [handoff](docs/HANDOFF.md) and [progress log](docs/PROGRESS.md) for integration status.
