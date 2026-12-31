"""A/B/C evaluation harness for BriefReady.

Modes:
  A = rules_only
  B = rules_ml
  C = full

Reads data/eval/eval_spec.json (15 dev / 5 held-out cases).
Tune thresholds ONLY on --split dev; run --split held_out once after freezing.

Usage (from repo root):
  python eval/run_eval.py --split dev --modes rules_only
  python eval/run_eval.py --split held_out --modes rules_only,rules_ml,full
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path
from typing import Dict, List

import numpy as np

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from backend.app.ml.generator import OllamaQuestionGenerator
from backend.app.ml.matcher import LazyMiniLMMatcher
from backend.app.engine.pipeline import run_review  # noqa: E402
from backend.app.schemas import ModeType, ReviewRequest  # noqa: E402

EVAL_SPEC_PATH = REPO_ROOT / "data" / "eval" / "eval_spec.json"


def _evaluate_mode(cases: List[Dict], mode: ModeType, matcher=None, generator=None) -> Dict:
    total = len(cases)
    span_total = 0
    span_valid = 0
    unsupported_tasks = 0
    recall_hits = 0
    recall_targets = 0
    top3_hits = 0
    top3_targets = 0
    conflict_expected = 0
    conflict_caught = 0
    latencies: List[float] = []
    fallbacks = 0
    matches = accepted = generated = answered = 0
    llm_times = []
    reasons = {}
    suggestion_hits = 0

    for case in cases:
        req = ReviewRequest(
            request_id=f"eval-{mode}-{case['id']}",
            revision=len(case.get("replies", [])),
            original_text=case["original_text"],
            replies=case.get("replies", []),
            mode=mode,
        )
        resp = run_review(req, matcher=matcher, generator=generator)
        matches += len(resp.ml_matches)
        accepted += sum(m.accepted for m in resp.ml_matches)
        labelled = set(case["expected"].get("confirmed_fields", []))
        detected = {e.field_id for e in resp.evidence if e.status == "confirmed"}
        suggestion_hits += len((labelled - detected) & {m.top_field_id for m in resp.ml_matches})
        generated += sum(q.origin == "ollama" for q in resp.questions)
        answered += resp.fallbacks.llm_used
        if mode == "full":
            llm_times.append(resp.latency_ms.llm)
        for reason in (resp.fallbacks.ml_fallback_reason, resp.fallbacks.llm_fallback_reason):
            if reason:
                reasons[reason] = reasons.get(reason, 0) + 1
        latencies.append(resp.latency_ms.total)
        if resp.fallbacks.ml_fallback_reason or resp.fallbacks.llm_fallback_reason:
            fallbacks += 1

        # Exact span check
        sources = {idx: text for idx, _label, text in req.get_sources()}
        for ev in resp.evidence:
            span_total += 1
            if ev.status == "missing":
                if ev.quote is None and ev.span is None and ev.source_index is None:
                    span_valid += 1
            elif (
                ev.source_index in sources
                and ev.span is not None
                and ev.quote is not None
                and sources[ev.source_index][ev.span.start : ev.span.end] == ev.quote
            ):
                span_valid += 1

        # Unsupported tasks check (must be 0!)
        task_blob = " ".join(t.title.lower() for t in resp.checklist)
        for forbidden in case["expected"].get("must_not_create_tasks", []):
            if forbidden.lower() in task_blob:
                unsupported_tasks += 1

        # Field recall (confirmed / excluded / unclear)
        found_confirmed = {e.field_id for e in resp.evidence if e.status == "confirmed"}
        found_excluded = {e.field_id for e in resp.evidence if e.status == "excluded"}
        found_unclear = {e.field_id for e in resp.evidence if e.status == "unclear"}

        for f in case["expected"].get("confirmed_fields", []):
            recall_targets += 1
            if f in found_confirmed:
                recall_hits += 1
        for f in case["expected"].get("excluded_fields", []):
            recall_targets += 1
            if f in found_excluded:
                recall_hits += 1
        for f in case["expected"].get("unclear_fields", []):
            recall_targets += 1
            if f in found_unclear:
                recall_hits += 1

        # Critical gaps in top 3 questions
        top3_fields = {q.field_id for q in resp.questions[:3]}
        for gap in case["expected"].get("critical_gaps", []):
            top3_targets += 1
            if gap in top3_fields:
                top3_hits += 1

        # Conflict detection recall
        found_conflicts = {c.field_id for c in resp.conflicts}
        for cf in case["expected"].get("conflict_fields", []):
            conflict_expected += 1
            if cf in found_conflicts:
                conflict_caught += 1

    arr = np.asarray(latencies, dtype=np.float64) if latencies else np.asarray([0.0])
    return {
        "mode": mode,
        "cases": total,
        "field_recall": round(recall_hits / recall_targets, 4) if recall_targets else 1.0,
        "unsupported_tasks": unsupported_tasks,
        "critical_gaps_in_top3": round(top3_hits / top3_targets, 4) if top3_targets else 1.0,
        "conflict_recall": (
            round(conflict_caught / conflict_expected, 4) if conflict_expected else 1.0
        ),
        "span_validity": round(span_valid / span_total, 4) if span_total else 1.0,
        "latency_p50_ms": round(float(np.percentile(arr, 50)), 3),
        "latency_p95_ms": round(float(np.percentile(arr, 95)), 3),
        "fallback_cases": fallbacks,
        "fallback_reasons": reasons,
        "ml_candidates": matches,
        "ml_accepted": accepted,
        "additional_top1_field_suggestions": suggestion_hits,
        "generated_questions": generated,
        "cases_with_generation": answered,
        "llm_stage_ms": {
            f"p{q}": round(float(np.percentile(llm_times, q)), 3) for q in (50, 95)
        } if llm_times else None,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Run BriefReady A/B/C evaluation.")
    parser.add_argument("--split", choices=["dev", "held_out", "all"], default="dev")
    parser.add_argument("--modes", default="rules_only")
    args = parser.parse_args()

    path = EVAL_SPEC_PATH
    if not path.exists():
        # Standalone backend downloads contain only the public development subset.
        path = REPO_ROOT / "eval" / "dev_cases.json"
        if args.split != "dev" or not path.exists():
            parser.error("Requested fixtures unavailable. Use the original repository for the full corpus.")
    spec = json.loads(path.read_text(encoding="utf-8"))
    cases = spec["cases"]
    if args.split != "all":
        cases = [c for c in cases if c["split"] == args.split]

    modes: List[ModeType] = [m.strip() for m in args.modes.split(",") if m.strip()]  # type: ignore[assignment]
    if not modes or any(m not in ("rules_only", "rules_ml", "full") for m in modes):
        parser.error("Expected rules_only, rules_ml or full")
    warmup = {}
    matcher = LazyMiniLMMatcher()
    generator = OllamaQuestionGenerator()
    if any(m != "rules_only" for m in modes):
        start = time.perf_counter()
        try:
            matcher.embed_texts(["Project requirements"])
        except Exception as exc:
            warmup["ml_error"] = type(exc).__name__
        warmup["ml_first_call_ms"] = round((time.perf_counter() - start) * 1000, 3)
    if "full" in modes:
        start = time.perf_counter()
        warmup["ollama_error"] = generator.warmup()
        warmup["ollama_load_ms"] = round((time.perf_counter() - start) * 1000, 3)
    summary = {
        "warmup": warmup,
        "split": args.split,
        "case_count": len(cases),
        "results": [_evaluate_mode(cases, m, matcher, generator) for m in modes],
    }
    generator.close()
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
