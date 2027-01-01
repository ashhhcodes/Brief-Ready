# BriefReady Testing & QA Guide

## 1. Backend Verification (Python 3.11 `.venv`)

Run from the repository root:

```powershell
# Full verification: pytest suite + scope pairs + approval replay
.\.venv\Scripts\python.exe -m backend.launch --verify
```

Expected results on the `499c4ef` release:
- `pytest backend/tests -q`: **121 passed, 0 failed** (2 dependency deprecation warnings: `opentelemetry._logs` and `StarletteDeprecationWarning` on `TestClient` + `httpx`).
- `eval/scope_replay.py --pairs`: **20/20 valid passed** and **20/20 changed edits blocked** across each of 5 fields (`owner`, `pages`, `launch_date`, `budget`, `features` — 100/100 total).
- `eval/approval_replay.py`: verifies pending → explicit approval → unsupported block → reapproval required → open conflict block → restore approved state.

### Individual Backend Commands
```powershell
.\.venv\Scripts\python.exe eval/scope_replay.py --pairs
.\.venv\Scripts\python.exe eval/approval_replay.py
.\.venv\Scripts\python.exe eval/live_check.py           # while --rules-only server is running
.\.venv\Scripts\python.exe eval/live_check.py --full    # while --warmup server + Ollama are running
```

## 2. Frontend Verification (`frontend/`)

```powershell
npm --prefix frontend test       # Vitest unit tests (9 passed, 0 failed)
npm --prefix frontend run build  # tsc -b && vite build (0 errors)
```

Current Vitest coverage:
- **`src/utils/offsets.test.ts` (4 tests):** leading/multiple non-BMP emojis, exact repeated quote disambiguation, invalid/out-of-bounds span safety.
- **`src/store/useBriefStore.test.ts` (5 tests):** stale `request_id`/`revision` response dropping, selective approval reopening on reply edit/conflict, blocked unsupported edit kept out of Approved Brief export, separate Brief vs. Questions builders, and `NEEDS_HUMAN_APPROVAL` refusing silent auto-approval.

## 3. Live Local Smoke Check
```powershell
# Terminal 1: backend (rules-only)
.\.venv\Scripts\python.exe -m backend.launch --rules-only

# Terminal 2: frontend dev server
npm --prefix frontend run dev
```

Verified on `feat/frontend`:
- `GET /health` → `200 OK` (`version: "0.2.0"`, `rules_ready: true`, `offset_unit: "unicode_code_point"`).
- CORS header `Access-Control-Allow-Origin: http://127.0.0.1:5173`.
- `POST /review` on Round 2 demo prompt → `200 OK`, exact Python code-point spans match source substrings.
- `POST /check` blocks `"Build a contact form"` (`UNAPPROVED_SCOPE_ADDITION`) and warns on `"Pages: Home, Contact"` (`NEEDS_HUMAN_APPROVAL`).

## 4. Manual Browser QA Checklist (Run Before Demo)
- [ ] **Emoji offsets:** Load the `"Search + maybe blog"` example (leading `🚀`), click each evidence row, and confirm the amber highlight lands on the exact quoted characters (zero off-by-one shift).
- [ ] **Repeated quotes:** Add a reply with duplicate sentences (e.g., `"No blog. No blog."`) and confirm clicking each row highlights only its matching occurrence.
- [ ] **Scope guard:** On the Round 2 demo prompt, try adding `"Build a contact form"` citing `pages` (`"Home and Contact"`). Confirm it stays inside **Proposed** marked **Blocked** and never appears in **Approved Checklist** or **Copy Approved Brief**.
- [ ] **Conflict & suspension:** Load `"Conflicting launch dates"` (`R2: 12 May 2027`, `R3: Maybe 17 May instead`). Confirm both quotes stay visible, dependent task is **Suspended**, and conflict appears as question `#1`.
- [ ] **Human approval gate:** Click **Approve** on a valid deliverable in Stage 3. Confirm the explicit `NEEDS_HUMAN_APPROVAL` dialog appears and approval only activates after clicking **I verified the evidence — approve**.
- [ ] **Clipboard block fallback:** Test Stage 4 with clipboard permissions blocked (or in a restricted preview iframe). Confirm the **ManualCopyModal** opens with text pre-selected for Ctrl+C / Cmd+C.
- [ ] **Keyboard navigation:** Tab through TopBar stages, open **Technical details**, press `Escape`, and verify focus returns to the **Technical details** button.
- [ ] **Mobile layout:** Resize viewport to `390×844` and confirm Stage 2 stacks cleanly into a single scrollable column with readable pills and no horizontal overflow.
- [ ] **Backend offline:** Stop the API and reload. Confirm **Backend offline** amber pill (icon + text) and **Retry health check** appear without crashing.

## Current Verification (`main` at `e1038ca`, 2027-01-01)

The following results describe the Finals release. They are separate from the `499c4ef` baseline above; its counts and evaluation artifacts remain unchanged.

- Backend pytest: **124/124** (121 baseline tests, 2 CORS tests, and 1 R4 regression test). The backend engine has not changed since `7d9b0d9`.
- Paired scope replay: **20/20** valid scope pairs and **100/100** unsupported edits blocked.
- Approval replay: **6/6** steps.
- Frontend Vitest: **34/34** across 9 files; production TypeScript and Vite build passed.
- Local headless Chromium Finals sprint: **38/38** assertions with zero console, page, or failed network errors.
- Live production smoke: **5/5** suites and **15/15** API calls to the Render backend returned HTTP 200; zero console, CORS, or failed network errors.
- Live `/health`: HTTP 200 in **668 ms**, with `rules_ready: true`, `ml_available: false`, `ollama_reachable: false`, `offset_unit: "unicode_code_point"`, and `version: "0.2.0"`.

Render's free tier can sleep between visits. Request `GET https://brief-ready-ba7d.onrender.com/health` up to 90 seconds before concluding the service is unavailable.
