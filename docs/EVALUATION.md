# BriefReady Evaluation Summary (`499c4ef` Release)

All figures below come directly from the verified backend release artifacts under [`eval/results/release/`](../eval/results/release/) and [`docs/HANDOFF.md`](HANDOFF.md) / [`docs/BACKEND_RELEASE.md`](BACKEND_RELEASE.md) at commit `499c4ef`. Earlier pre-release PDF numbers are intentionally excluded.

## 1. Automated Verification & Regression Suites

| Suite / Artifact | Observed Result |
| --- | --- |
| Pytest (`python -m backend.launch --verify`, core & ML envs) | **121 passed, 0 failed** (2 dependency deprecation warnings) |
| Frontend Vitest (`npm --prefix frontend test`) | **9 passed, 0 failed** (2 test files) |
| Frontend Type-check & Build (`npm --prefix frontend run build`) | Passed (`tsc -b && vite build`) |
| Paired scope edits ([`pairs.json`](../eval/results/release/pairs.json)) | **100/100** supported edits accepted, **100/100** changed controls blocked (20 pairs × 5 fields) |
| Feature scope contrasts ([`contrast.json`](../eval/results/release/contrast.json)) | **36/36** variants passed across 6 feature cue groups |
| Retrieval probes ([`retrieval.json`](../eval/results/release/retrieval.json)) | **20/20** expected first example; incompatible suggestions dropped **13 → 0** after state filtering |

### Retrieval Probe Breakdown ([`retrieval.json`](../eval/results/release/retrieval.json))

| Ranker | Probes | Covered | Correct First | Returned Examples | Incompatible |
| --- | --- | --- | --- | --- | --- |
| `bm25` (unfiltered) | 20 | 20 | 20 | 35 | **13** |
| `state_bm25` (field + state filter) | 20 | 20 | 20 | 22 | **0** |
| `state_hybrid` (filter + BM25/MiniLM RRF `k=60`) | 20 | 20 | 20 | 25 | **0** |

## 2. Development Set A/B/C Evaluation (15 Briefs — [`dev.json`](../eval/results/release/dev.json))

Warmup timings measured **separately** outside timed request arrays:
- MiniLM first-call warmup: **4,358.12 ms** (`4.36 s`)
- Ollama model load warmup: **3,645.03 ms** (`3.65 s`)

| Mode | Field Recall | Unsupported Tasks | Critical Gaps in Top 3 | Conflict Recall | Span Validity | Latency p50 | Latency p95 | Timeouts / Fallbacks |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `rules_only` | **35/35** (`1.0`) | **0** | **38/39** (`0.9744`) | **100%** | **100%** | `0.405 ms` | `1.824 ms` | `0 / 15` |
| `rules_ml` | **35/35** (`1.0`) | **0** | **38/39** (`0.9744`) | **100%** | **100%** | `0.419 ms` | `0.775 ms` | `0 / 15` |
| `full` (warm CPU) | **35/35** (`1.0`) | **0** | **38/39** (`0.9744`) | **100%** | **100%** | `2.59 s` (`2594.6 ms`) | `3.58 s` (`3580.1 ms`) | `0 / 15` |

### Timing Margin Comparison (`full` mode)
- **Before 50% timing margin** ([`before_margin.json`](../eval/results/release/before_margin.json)): `p50 = 2.94 s`, `p95 = 4.99 s`, **2/15 `ollama_timeout` fallbacks** (`ml_first_call_ms = 5,626.63 ms`, `ollama_load_ms = 5,412.38 ms`).
- **After timing margin** ([`dev.json`](../eval/results/release/dev.json)): `p50 = 2.59 s`, `p95 = 3.58 s`, **0/15 timeouts**. Each brief generated 1 validated LLM question (`15/15` cases); remaining questions intentionally retained deterministic templates.

## 3. Honest Limitations & Caveats
1. **No fresh `held_out` run on `499c4ef`:** The 5 held-out cases were kept frozen and not rerun for this release report.
2. **Development set informed rule changes:** The 15 `dev` briefs guided rule improvements (including readership and decision-authority patterns), so dev scores are in-sample diagnostics rather than an unbiased generalization benchmark.
3. **Zero unmatched ML candidates on dev:** `ml_candidates = 0` across all 15 dev cases, meaning `rules_ml` did not exercise MiniLM's fallback matching path on this set.
4. **Probes share tagging policy:** The 20 authored retrieval probes were written under the same decision-state tagging policy used by the state filter, so `state_bm25` and `state_hybrid` both scored `20/20` on the first result.
5. **No blind human trial yet:** Human-rated question clarity, reviewer trust, and time saved on real freelance briefs remain unmeasured.
6. **Hardware variance:** CPU latency depends on local laptop hardware and concurrent load; rerun `eval/run_eval.py` on the demo machine before presenting live timings.

## Current Product Verification (`main` at `e1038ca`, 2027-01-01)

This is a current software verification snapshot, not a new evaluation run. The `499c4ef` evaluation tables and their limitations above are preserved verbatim, and no evaluation JSON files were changed.

| Verification | Result |
| --- | --- |
| Backend pytest | **124/124** (121 baseline + 2 CORS + 1 R4 regression) |
| Paired scope replay | **20/20** valid scope pairs; **100/100** edits blocked |
| Approval replay | **6/6** steps |
| Frontend Vitest | **34/34** across 9 files; production build passed |
| Local headless Chromium | **38/38** Finals sprint assertions; zero console/page/network errors |
| Live production smoke | **5/5** suites; **15/15** Render API calls returned HTTP 200; zero console/CORS errors |
| Live health | **668 ms**, `rules_ready: true`, `ml_available: false`, `ollama_reachable: false`, `offset_unit: "unicode_code_point"`, version `0.2.0` |

No new held-out evaluation, blind freelancer trial, or human-rated question-quality result is claimed here.
