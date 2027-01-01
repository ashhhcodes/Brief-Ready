<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="./docs/assets/readme/hero-dark.svg" />
    <source media="(prefers-color-scheme: light)" srcset="./docs/assets/readme/hero-light.svg" />
    <img alt="BriefReady — quote-backed, human-approved scope review" src="./docs/assets/readme/hero-light.svg" width="100%" />
  </picture>
</p>

<p align="center">
  <a href="https://brief-ready-seven-snowy.vercel.app">Open the live app</a> ·
  <a href="https://brief-ready-ba7d.onrender.com/docs">Explore the API</a> ·
  <a href="https://brief-ready-ba7d.onrender.com/health">Check backend health</a> ·
  <a href="https://github.com/ashhhcodes/Brief-Ready">Source repository</a>
</p>

## 1. Turn messy client messages into a reviewable brief

BriefReady takes an English website request and its follow-up replies, then builds an editable brief, a deliverables checklist, and up to five prioritized client questions. Each grounded decision points back to an exact quote. Missing information stays **To be confirmed**; exclusions stay outside the checklist; a reviewer decides what gets approved.

It is built for the familiar scope puzzle: “Add search, not a blog. Budget is ₹45,000.” The request can support search and exclude the blog, while a later unsupported budget edit is stopped by the evidence check.

## 2. Jump into the product

| Open | What you’ll find |
| --- | --- |
| [Live BriefReady app](https://brief-ready-seven-snowy.vercel.app) | Paste a request, review evidence, resolve replies, and export. |
| [Live API docs](https://brief-ready-ba7d.onrender.com/docs) | Inspect `GET /health`, `POST /review`, and `POST /check`. |
| [Live health response](https://brief-ready-ba7d.onrender.com/health) | Rules readiness and hosted runtime status. |
| [Architecture notes](docs/ARCHITECTURE.md) | Deterministic core, optional local inference, and frontend flow. |

The hosted Render API is configured rules-only. Optional model enhancement runs locally when configured; model weights are not hosted with the Render service.

## 3. Review in four stages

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

## 4. A reply can change the decision without erasing its history

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="./docs/assets/readme/conflict-lifecycle-dark.svg" />
    <source media="(prefers-color-scheme: light)" srcset="./docs/assets/readme/conflict-lifecycle-light.svg" />
    <img alt="R1 through R4 launch-date lifecycle, including conflict suspension, final resolution, and undo" src="./docs/assets/readme/conflict-lifecycle-light.svg" width="100%" />
  </picture>
</p>

The sequence `Launch ASAP.` → `Go live on 12 May 2027.` → `Maybe 17 May instead.` keeps the tentative change attached to its source, shows both date quotes, and suspends the launch task. `Final date is 17 May 2027.` clears that conflict and restores the task for review; it does not approve the task. Deleting R4 reopens the R2/R3 conflict and revokes the launch approval while preserving unrelated page approval.

The **Changes from this reply** strip makes opened or cleared conflicts and reopened approvals visible after each reply action.

## 5. Follow the evidence through the system

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="./docs/assets/readme/architecture-dark.svg" />
    <source media="(prefers-color-scheme: light)" srcset="./docs/assets/readme/architecture-light.svg" />
    <img alt="Vercel frontend, HTTPS API, Render rules-only service, deterministic engine, and optional local enhancement" src="./docs/assets/readme/architecture-light.svg" width="100%" />
  </picture>
</p>

The browser sends requests to the stateless FastAPI service over HTTPS. `GET /health` reports readiness, `POST /review` builds the evidence view, and `POST /check` validates edits and approvals. The deterministic Layer A engine handles extraction, exact-span verification, conflicts, and decision replay. Optional MiniLM, retrieval, and Ollama enhancements run locally and can fall back to rules and templates.

## 6. Keep scope and privacy boundaries visible

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="./docs/assets/readme/trust-boundary-dark.svg" />
    <source media="(prefers-color-scheme: light)" srcset="./docs/assets/readme/trust-boundary-light.svg" />
    <img alt="Verified and guarded lanes separate approved work, exclusions, proposed scope, approval gates, and question drafts" src="./docs/assets/readme/trust-boundary-light.svg" width="100%" />
  </picture>
</p>

- **Evidence stays attached.** API spans use Python Unicode code points; the frontend converts them to UTF-16 ranges for exact highlights.
- **New scope stays proposed.** `UNAPPROVED_SCOPE_ADDITION` blocks unsupported additions from the approved checklist.
- **Approval stays human.** `NEEDS_HUMAN_APPROVAL` requires an explicit reviewer action.
- **Client text stays in the tab.** The frontend does not persist messages to browser storage. The backend has no client-message database and logs request metadata rather than bodies.
- **Draft handoff stays a draft.** WhatsApp and email links contain Open Questions text, respect a 1,900-character URL limit, and open a draft without sending it.

See [privacy and data handling](docs/PRIVACY.md) and the [HTTP and offset contract](docs/API_CONTRACT.md) for details.

## 7. See the live review flow

Screenshots below were captured from the production Vercel app using synthetic demo requests.

<p align="center">
  <img alt="Stage 2 evidence review on desktop, with confirmed pages, unclear style and date, exclusions, missing fields, and questions" src="./docs/assets/screenshots/stage2-review-desktop.png" width="100%" />
</p>

<p align="center">
  <img alt="R4 reply audit showing the launch conflict cleared and awaiting human confirmation" src="./docs/assets/screenshots/r4-reply-audit.png" width="100%" />
</p>

<p align="center">
  <img alt="Stage 4 desktop export with separate copy actions and WhatsApp and email draft links" src="./docs/assets/screenshots/stage4-handoff-desktop.png" width="100%" />
</p>

<p align="center">
  <img alt="Stage 4 export at 375-pixel mobile width" src="./docs/assets/screenshots/stage4-mobile-375.png" width="375" />
</p>

## 8. Run and verify locally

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

At `6ae1e39`, the verified suite had **124 backend tests** and **19 frontend tests** passing; the frontend production build passed. The backend verification command also runs paired scope checks and the approval replay. The published evaluation snapshot remains labeled with its release commit and its caveats; it was not a fresh held-out evaluation.

## 9. Project notes, docs, and contributors

<details>
  <summary><strong>Documentation map</strong></summary>

- [Architecture](docs/ARCHITECTURE.md)
- [API contract and offsets](docs/API_CONTRACT.md)
- [Testing and QA](docs/TESTING.md)
- [Evaluation and limitations](docs/EVALUATION.md)
- [Privacy and data handling](docs/PRIVACY.md)
- [Three-minute demo](docs/DEMO.md)
- [Roadmap](docs/ROADMAP.md)
- [Dependencies and disclosures](docs/DISCLOSURE.md)
- [Verified contributions](docs/CONTRIBUTIONS.md)

</details>

<details>
  <summary><strong>Evaluation snapshot and honest limits</strong></summary>

The release evaluation in [`docs/EVALUATION.md`](docs/EVALUATION.md) reports 35/35 labeled fields recovered across its 15 development briefs and 100/100 supported edits accepted plus 100/100 changed controls blocked. The development set informed rule changes; those figures are not an unbiased generalization benchmark. The release report did not rerun held-out cases, and human-rated question quality and time saved remain unmeasured.

</details>

<details>
  <summary><strong>Team and attribution</strong></summary>

The current ownership and verified git-history notes are in [Contributions](docs/CONTRIBUTIONS.md). AI coding tools used during development are listed in [Disclosures](docs/DISCLOSURE.md).

</details>
