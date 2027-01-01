<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="./docs/assets/readme/hero-dark.svg" />
    <source media="(prefers-color-scheme: light)" srcset="./docs/assets/readme/hero-light.svg" />
    <img alt="BriefReady — quote-backed, human-approved scope review" src="./docs/assets/readme/hero-light.svg" width="100%" />
  </picture>
</p>

<p align="center">
  <img alt="4-stage workflow" src="https://img.shields.io/badge/Workflow-4_Stages-4F46E5?style=for-the-badge" />
  <img alt="At most five open questions" src="https://img.shields.io/badge/Open_Questions-Max_5-0284C7?style=for-the-badge" />
  <img alt="Human approval required" src="https://img.shields.io/badge/Approvals-Human_Only-059669?style=for-the-badge" />
  <img alt="Evidence offsets use Unicode code points" src="https://img.shields.io/badge/Offsets-Unicode_Code_Points-D97706?style=for-the-badge" />
</p>

<p align="center">
  <a href="https://brief-ready-seven-snowy.vercel.app">Open the live app</a> ·
  <a href="https://brief-ready-ba7d.onrender.com/docs">Explore the API</a> ·
  <a href="https://brief-ready-ba7d.onrender.com/health">Check backend health</a> ·
  <a href="https://github.com/ashhhcodes/Brief-Ready">Source repository</a>
</p>

## Tech Stack

<p align="center"><strong>Core Stack</strong><br />
  <img alt="Python 3.11+" src="https://img.shields.io/badge/Python-3.11%2B-3776AB?style=for-the-badge&amp;logo=python&amp;logoColor=white" />
  <img alt="FastAPI 0.163.0" src="https://img.shields.io/badge/FastAPI-0.163.0-009688?style=for-the-badge&amp;logo=fastapi&amp;logoColor=white" />
  <img alt="Pydantic 2.13.4" src="https://img.shields.io/badge/Pydantic-2.13.4-E92063?style=for-the-badge&amp;logo=pydantic&amp;logoColor=white" />
  <img alt="React 18.3.1" src="https://img.shields.io/badge/React-18.3.1-20232A?style=for-the-badge&amp;logo=react&amp;logoColor=61DAFB" />
  <img alt="TypeScript 5.7.2" src="https://img.shields.io/badge/TypeScript-5.7.2-3178C6?style=for-the-badge&amp;logo=typescript&amp;logoColor=white" />
  <img alt="Vite 6.0.7" src="https://img.shields.io/badge/Vite-6.0.7-646CFF?style=for-the-badge&amp;logo=vite&amp;logoColor=white" />
  <img alt="Tailwind CSS 3.4.17" src="https://img.shields.io/badge/Tailwind_CSS-3.4.17-06B6D4?style=for-the-badge&amp;logo=tailwindcss&amp;logoColor=white" />
  <img alt="Zustand 5.0.2" src="https://img.shields.io/badge/Zustand-5.0.2-443E38?style=for-the-badge" />
</p>

<p align="center"><strong>Testing &amp; Infrastructure</strong><br />
  <img alt="Pytest 9.1.1" src="https://img.shields.io/badge/Pytest-9.1.1-0A9EDC?style=for-the-badge&amp;logo=pytest&amp;logoColor=white" />
  <img alt="Vitest 2.1.8" src="https://img.shields.io/badge/Vitest-2.1.8-6E9F18?style=for-the-badge&amp;logo=vitest&amp;logoColor=white" />  <img alt="Playwright QA tooling" src="https://img.shields.io/badge/Playwright-QA_Only-2EAD33?style=for-the-badge&amp;logo=playwright&amp;logoColor=white" />
  <img alt="Render hosted rules-only API" src="https://img.shields.io/badge/Render-Rules--only-0F172A?style=for-the-badge&amp;logo=render&amp;logoColor=46E3B7" />
  <img alt="Vercel hosted frontend" src="https://img.shields.io/badge/Vercel-Frontend-000000?style=for-the-badge&amp;logo=vercel&amp;logoColor=white" />
  <img alt="Ollama local optional" src="https://img.shields.io/badge/Ollama_Local_Optional-qwen2.5%3A1.5b-334155?style=for-the-badge&amp;logo=ollama&amp;logoColor=white" />
</p>

BriefReady turns a website request and its follow-up replies into an editable brief, a deliverables checklist, and up to five prioritized questions. Every grounded decision points back to the client’s words. Missing information stays **To be confirmed**, exclusions stay out of the task list, and a human reviewer decides what gets approved.

The hosted Render service runs the deterministic rules engine. Optional model enhancement runs locally when configured; model weights are not hosted with Render. Playwright is used for browser QA in the external QA workspace and is not a shipped app dependency.

Render's free tier may sleep between visits. Allow up to 90 seconds for the first health request to wake the service; the production smoke check on `e1038ca` returned `/health` in 668 ms.

### Finals Frontend Features

| Feature | What reviewers can try |
| --- | --- |
| Client-side voice dictation | Web Speech API accents `en-IN`, `en-US`, and `en-GB`; dictation only appends to the editable draft and never submits. Unsupported browsers show a typing fallback. |
| Non-Latin script notice | Calls out scripts outside the current English audit path while ignoring emoji and ordinary Latin accents; Unicode code-point offsets remain the contract. |
| Judge playground | Three scenario cards, a guided R1–R4 reply stepper, and **Try breaking the scope guard** for a live `/check` demonstration. |
| Brief readiness and question impact | Live counts and priority/reason tags derived from review, approval, conflict, and proposed-item state. |
| Client-ready deliverables | Separate approved Markdown download and print sign-off sheet; proposed work and open questions stay out of the approved brief. |
| Local draft save and resume | Versioned `.briefready.json` export/import with a 1 MB limit; imported approvals are untrusted and trigger fresh review. |
| Quote navigation | Selecting evidence scrolls to the exact quote, shows its source label, and briefly pulses the match. |

### Current verification (`main` at `e1038ca`)

<p align="center">
  <img alt="Backend tests 124/124" src="https://img.shields.io/badge/Pytest-124%2F124-0A9EDC?style=for-the-badge&amp;logo=pytest&amp;logoColor=white" />
  <img alt="Frontend tests 34/34" src="https://img.shields.io/badge/Vitest-34%2F34-6E9F18?style=for-the-badge&amp;logo=vitest&amp;logoColor=white" />
  <img alt="Local Chromium assertions 38/38" src="https://img.shields.io/badge/Local_Chromium-38%2F38-2EAD33?style=for-the-badge&amp;logo=playwright&amp;logoColor=white" />
  <img alt="Live production smoke suites 5/5" src="https://img.shields.io/badge/Live_Smoke-5%2F5-0F766E?style=for-the-badge" />
</p>

| Check | Result |
| --- | --- |
| Backend pytest | **124/124** (121 baseline tests, 2 CORS tests, and 1 R4 regression test) |
| Paired scope replay | **20/20** valid scope pairs; **100/100** unsupported edits blocked |
| Approval replay | **6/6** steps |
| Frontend Vitest | **34/34** across 9 files; TypeScript and Vite production build passed |
| Local headless Chromium | **38/38** assertions; zero console, page, or network errors |
| Live production smoke on `e1038ca` | **5/5** suites; **15/15** API calls to Render returned HTTP 200; `/health` took **668 ms**; zero console or CORS errors |

The hosted backend reports `rules_ready: true`, `ml_available: false`, and `ollama_reachable: false`. The live deployment is rules-only; Ollama weights are not hosted on Render.

## Review in four stages

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="./docs/assets/readme/workflow-pipeline-dark.svg" />
    <source media="(prefers-color-scheme: light)" srcset="./docs/assets/readme/workflow-pipeline-light.svg" />
    <img alt="Four stages: paste a brief, audit evidence, resolve replies, and separate exports" src="./docs/assets/readme/workflow-pipeline-light.svg" width="100%" />
  </picture>
</p>

1. **Paste Request** preserves the client’s words and starts with the offline rules engine.
2. **Review** groups confirmed, unclear, missing, and excluded evidence. Select an evidence row to highlight its exact Unicode substring.
3. **Resolve** shows reply history and conflicts, then asks a human to confirm grounded items before approval.
4. **Export** keeps Approved Brief and Open Questions as separate copy actions. Open Questions can also open as a WhatsApp or email draft; BriefReady never sends messages.

## See the live review flow

Screenshots below were captured from the production Vercel app using synthetic demo requests.

<p align="center">
  <img alt="Stage 2 desktop evidence review, with confirmed pages, unclear style and date, exclusions, missing fields, and questions" src="./docs/assets/screenshots/stage2-review-desktop.png" width="100%" />
</p>

<p align="center">
  <img alt="R4 reply audit showing the launch conflict cleared and awaiting human confirmation" src="./docs/assets/screenshots/r4-reply-audit.png" width="398" height="190" />
</p>

<p align="center">
  <img alt="Stage 4 desktop export with separate copy actions and WhatsApp and email draft links" src="./docs/assets/screenshots/stage4-handoff-desktop.png" width="100%" />
</p>

<p align="center">
  <img alt="Stage 4 export at 375-pixel mobile width" src="./docs/assets/screenshots/stage4-mobile-375.png" width="375" />
</p>

## Follow the evidence through the system

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="./docs/assets/readme/architecture-dark.svg" />
    <source media="(prefers-color-scheme: light)" srcset="./docs/assets/readme/architecture-light.svg" />
    <img alt="Vercel frontend, HTTPS gateway, Render rules-only service, deterministic engine, and optional local enhancement" src="./docs/assets/readme/architecture-light.svg" width="100%" />
  </picture>
</p>

| Runtime | Responsibility |
| --- | --- |
| Vercel frontend | React and Vite UI; tab-memory state through Zustand. |
| HTTPS gateway | `GET /health`, `POST /review`, and `POST /check`; configured CORS origins. |
| Render service | FastAPI rules-only mode with request body access logging disabled. |
| Deterministic engine | Rules extraction, exact Unicode span verification, conflict handling, and decision replay. |
| Optional local runtime | Lazy local MiniLM, retrieval, and Ollama enhancement with rules/template fallback. |

## A reply can change the decision without erasing its history

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="./docs/assets/readme/conflict-lifecycle-dark.svg" />
    <source media="(prefers-color-scheme: light)" srcset="./docs/assets/readme/conflict-lifecycle-light.svg" />
    <img alt="R1 through R4 launch-date lifecycle, including conflict suspension, final resolution, and undo" src="./docs/assets/readme/conflict-lifecycle-light.svg" width="100%" />
  </picture>
</p>

A tentative R3 date keeps both sources visible and suspends the launch task without disturbing unrelated approvals. An explicit R4 date clears the conflict and restores the task for review; it does not approve the task. Deleting R4 reopens the R2/R3 conflict and revokes the launch approval while preserving unrelated page approval.

<details>
  <summary><strong>Replay the R1–R4 decision lifecycle</strong></summary>

`Launch ASAP.` → `Go live on 12 May 2027.` → `Maybe 17 May instead.` → `Final date is 17 May 2027.` → explicitly approve citing R4 → delete R4.

The **Changes from this reply** strip reports opened or cleared conflicts and reopened approvals after reply actions.

</details>

## Keep scope and privacy boundaries visible

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="./docs/assets/readme/trust-boundary-dark.svg" />
    <source media="(prefers-color-scheme: light)" srcset="./docs/assets/readme/trust-boundary-light.svg" />
    <img alt="Verified and guarded lanes separate approved work, exclusions, proposed scope, approval gates, and question drafts" src="./docs/assets/readme/trust-boundary-light.svg" width="100%" />
  </picture>
</p>

| Guardrail | What it means in the app |
| --- | --- |
| Evidence spans | The API uses Python Unicode code-point offsets; the frontend converts them to UTF-16 ranges for exact highlights. |
| Proposed scope | `UNAPPROVED_SCOPE_ADDITION` blocks unsupported additions from the approved checklist. |
| Human approval | `NEEDS_HUMAN_APPROVAL` requires an explicit reviewer action. |
| Client text privacy | The frontend does not persist messages to browser storage. The backend has no client-message database and logs request metadata rather than bodies. |
| Draft handoff | WhatsApp and email links contain Open Questions text, respect a 1,900-character URL limit, and open a draft without sending it. |

See [privacy and data handling](docs/PRIVACY.md) and the [HTTP and offset contract](docs/API_CONTRACT.md) for details.

## Scorecard and local quickstart

The published evaluation reports 35/35 labeled fields recovered on the 15 development briefs, 100/100 supported edits accepted, and 100/100 changed controls blocked. The development set informed rule changes, so these figures are not an unbiased generalization benchmark. The release report did not rerun held-out cases; human-rated question quality and time saved remain unmeasured.

At release commit `6ae1e39`, the verified suite had **124 backend tests** and **19 frontend tests** passing, and the frontend production build passed. These are release snapshot counts, not a new run against this documentation branch. The newer `e1038ca` results are listed above; the `499c4ef` evaluation baseline remains unchanged.

<details>
  <summary><strong>Backend: install, verify, and run rules-only</strong></summary>

From the repository root with Python 3.11 and a virtual environment:

```powershell
python -m pip install -r backend/requirements-lock.txt
.\.venv\Scripts\python.exe -m backend.launch --verify
.\.venv\Scripts\python.exe -m backend.launch --rules-only
```

</details>

<details>
  <summary><strong>Frontend: install, test, and build</strong></summary>

```powershell
npm --prefix frontend ci
npm --prefix frontend test
npm --prefix frontend run build
npm --prefix frontend run dev
```

</details>

## Project docs

- [Architecture](docs/ARCHITECTURE.md)
- [API contract and offsets](docs/API_CONTRACT.md)
- [Testing and QA](docs/TESTING.md)
- [Evaluation and limitations](docs/EVALUATION.md)
- [Privacy and data handling](docs/PRIVACY.md)
- [Three-minute demo](docs/DEMO.md)
- [Roadmap](docs/ROADMAP.md)
- [Dependencies and disclosures](docs/DISCLOSURE.md)
- [Verified contributions](docs/CONTRIBUTIONS.md)

Ownership and verified git-history notes are in [Contributions](docs/CONTRIBUTIONS.md). AI coding tools used during development are listed in [Disclosures](docs/DISCLOSURE.md).
