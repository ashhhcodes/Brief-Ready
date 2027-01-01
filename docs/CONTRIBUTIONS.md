# BriefReady Team Contributions

Ownership and contributions below reflect actual git history and branch records, using release baseline `e1038ca` on `main`.

## Ashish Maurya
- **Initial scaffold & Layer A baseline (10 commits, `fc1e15e` → `f9cc6e0`):**
  - Repository governance (`AGENTS.md`, `.gitignore`, `.codex/README.md`, `README.md`), team playbooks under `docs/team/`, `docs/API_CONTRACT.md`, `docs/REPRODUCIBILITY.md`, `docs/HANDOFF.md`, `docs/PROGRESS.md`.
  - FastAPI service, Pydantic schemas, config, initial Layer A engine (`clause_splitter.py`, `extractor.py`, `conflicts.py`, `verifier.py`, `brief_builder.py`, `pipeline.py`), lazy Layer B wrappers (`matcher.py`, `retriever.py`, `generator.py`), 25-test starter suite, `data/templates.json`, `data/question_examples.json` (30 examples), `data/eval/eval_spec.json` (15 dev / 5 held-out), and `eval/run_eval.py`.
  - Python `3.11.9` lockfile (`backend/requirements-lock.txt`) and Layer A checkpoint handoff to Asrar.
- **Frontend (`feat/frontend`, `4be71cb` → `4afb8cc`):**
  - React 18 + TypeScript + Vite + Tailwind + Zustand 4-stage workflow UI (`Stage1Paste`, `Stage2Review`, `Stage3Resolve`, `Stage4Export`), `TopBar`, `StatusPill`, `TechnicalDrawer`, `ManualCopyModal`.
  - Exact Unicode code-point ↔ UTF-16 converter (`offsets.ts`), typed API client (`services/api.ts`), stale-response & selective approval reopening store (`useBriefStore.ts`), separate export builders (`exportBuilders.ts`), and 9 Vitest unit tests.
  - Round 2 submission documentation pack, `.gitignore` hygiene, and `frontend/vercel.json`.

## Asrar Mulla
- **Backend release candidate (PR #1, merge commit `499c4ef`, commits `27a2352` → `4b93ad5`):**
  - Pinned `all-MiniLM-L6-v2` revision (`1110a243fdf4706b3f48f1d95db1a4f5529b4d41`), Ollama `qwen2.5:1.5b-instruct` digest, and `BRIEFREADY_RULES_ONLY` offline mode.
  - Added active-view decision derivation (`decisions.py`), optional approval receipt preview (`gateway.py`), tightened `verifier.py`, `brief_builder.py`, and `extractor.py` ranking/scope behavior.
  - Upgraded `retriever.py` with field + decision-state filtering and BM25/MiniLM RRF, plus `generator.py` validation and 50% timing margin budget (`4.95 s`).
  - Added `backend/launch.py` (`--verify`, `--rules-only`, `--warmup`), expanded test suite to **121 passing pytest tests**, and built replay/evaluation scripts (`scope_replay.py`, `approval_replay.py`, `contrast_review.py`, `retrieval_probes.py`, `live_check.py`).
  - Authored `docs/BACKEND_RELEASE.md`, `docs/RESEARCH.md` (20-paper review), and recorded release artifacts under `eval/results/release/`.

## Pending / To Be Assigned Before Final Submission
- **Frontend deployment (Vercel):** `[TBD — assign owner]`
- **Backend hosted rules-only deployment (Render/Railway; set `BRIEFREADY_ALLOWED_ORIGINS`):** `[TBD — assign owner]`
- **3-minute Round 2 demo video recording:** `[TBD — assign owner]`
- **Pitch deck final check & judge Q&A sheet:** `[TBD — assign owner]`

## Post-Release Git History Through `e1038ca`

The following entries map to commits present in the repository log; they record project work and do not change the pending owner assignments above.

- **CORS deployment configuration (`e4d1095`):** added `BRIEFREADY_ALLOWED_ORIGINS` support and its configuration tests.
- **R4 final-date conflict resolution (`7cafdcb`, merge `7d9b0d9`):** accepted explicit final launch-date replies and added the decision replay regression coverage.
- **WhatsApp/Email handoff and reply audit (`19fefcf`, `d195849`, merge `6ae1e39`):** added safe Open Questions draft helpers, reply-diff summaries, and the corresponding Stage 2/Stage 4 UI.
- **Interactive README and visuals (`0a27f6b`, merge `7efae79`, `b5adf96`, `188395b`, merge `07cb269`):** added and polished ten dual-theme SVGs, production screenshots, and the tech-stack badge strip.
- **Finals frontend upgrade (`725daf5`, `2531f12`, `cf7a815`, merge `e1038ca`):** added the seven frontend features documented in the README, with no backend changes or new npm dependencies.
