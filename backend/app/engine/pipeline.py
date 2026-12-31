"""Orchestrates Layer A (rules_only) and optional Layer B (rules_ml / full) with safe fallbacks."""

from __future__ import annotations

import time
from typing import List

from ..ml.generator import OllamaQuestionGenerator
from ..ml.matcher import LazyMiniLMMatcher
from ..ml.retriever import HybridRRFRetriever
from ..schemas import (
    FallbackFlags,
    LatencyMetrics,
    MLMatchRecord,
    ModeType,
    QuestionItem,
    ReviewRequest,
    ReviewResponse,
)
from .brief_builder import build_brief_and_questions, get_template_question
from .conflicts import detect_conflicts
from .extractor import extract_evidence

_matcher = LazyMiniLMMatcher()
_retriever = HybridRRFRetriever()
_generator = OllamaQuestionGenerator()


def get_ml_status() -> tuple[bool, bool]:
    """Return (ml_loaded, ml_available) without triggering model downloads or loads."""
    return _matcher.is_loaded(), _matcher.is_available()


def check_ollama_health() -> bool:
    """Non-blocking health probe to local Ollama."""
    return _generator.is_reachable()


def run_review(
    req: ReviewRequest,
    *,
    matcher: LazyMiniLMMatcher | None = None,
    retriever: HybridRRFRetriever | None = None,
    generator: OllamaQuestionGenerator | None = None,
) -> ReviewResponse:
    """Execute review pipeline in rules_only, rules_ml, or full mode."""
    active_matcher = matcher or _matcher
    active_retriever = retriever or _retriever
    active_generator = generator or _generator

    t_total = time.perf_counter()
    sources = req.get_sources()

    # Layer A: Deterministic rules (always runs, always works offline)
    t_rules = time.perf_counter()
    evidence, unmatched_clauses = extract_evidence(sources)
    conflicts = detect_conflicts(evidence)
    draft_brief, checklist, dependencies, open_decisions, questions = build_brief_and_questions(
        evidence, conflicts
    )
    rules_ms = round((time.perf_counter() - t_rules) * 1000, 3)

    ml_ms = 0.0
    retrieval_ms = 0.0
    llm_ms = 0.0
    ml_matches: List[MLMatchRecord] = []
    fallbacks = FallbackFlags()
    mode_effective: ModeType = "rules_only"

    # Layer B.1: Optional lazy MiniLM paraphrase-to-field matching
    if req.mode in ("rules_ml", "full"):
        t_ml = time.perf_counter()
        matches, ml_used, ml_reason = active_matcher.match_clauses(unmatched_clauses)
        ml_ms = round((time.perf_counter() - t_ml) * 1000, 3)
        ml_matches = matches
        fallbacks.ml_used = ml_used
        fallbacks.ml_fallback_reason = ml_reason
        if ml_used:
            mode_effective = "rules_ml"

    # Layer B.2: Retrieval + optional Ollama structured phrasing for open fields
    if req.mode == "full":
        t_ret = time.perf_counter()
        open_fields = {d.field_id for d in open_decisions}
        retrieved_by_field = {}
        for q in questions:
            if q.field_id in open_fields:
                ctx_text = " ".join(
                    e.quote for e in evidence if e.field_id == q.field_id and e.quote
                ) or q.field_id
                hits, _ = active_retriever.retrieve(
                    field_id=q.field_id,
                    query_text=ctx_text,
                    open_fields=open_fields,
                    embed_fn=(active_matcher.embed_texts if fallbacks.ml_used else None),
                )
                retrieved_by_field[q.field_id] = hits
        retrieval_ms = round((time.perf_counter() - t_ret) * 1000, 3)

        t_llm = time.perf_counter()
        updated_questions: List[QuestionItem] = []
        any_llm_used = False
        first_llm_error: str | None = None

        for q in questions:
            hits = retrieved_by_field.get(q.field_id, [])
            if q.reason == "conflict":
                # Keep conflict questions strictly deterministic so both quotes stay verbatim
                updated_questions.append(q)
                continue
            if not hits:
                # Weak retrieval -> neutral prompt / manual classification, never invent a task
                updated_questions.append(
                    q.model_copy(
                        update={
                            "question": get_template_question(q.field_id, "manual_review"),
                            "origin": "neutral_fallback",
                            "example_ids": [],
                        }
                    )
                )
                continue

            generated, err = active_generator.generate_question(
                field_id=q.field_id,
                reason=q.reason,
                open_fields=open_fields,
                retrieved_examples=hits,
                client_context_summary=f"Field '{q.field_id}' is currently '{q.reason}'.",
            )
            if generated is not None:
                any_llm_used = True
                updated_questions.append(
                    q.model_copy(
                        update={
                            "question": generated.question,
                            "example_ids": generated.example_ids,
                            "origin": "ollama",
                        }
                    )
                )
            else:
                if first_llm_error is None:
                    first_llm_error = err
                updated_questions.append(
                    q.model_copy(
                        update={
                            "question": get_template_question(q.field_id, q.reason),
                            "example_ids": [h.example.id for h in hits],
                            "origin": "template",
                        }
                    )
                )

        llm_ms = round((time.perf_counter() - t_llm) * 1000, 3)
        questions = updated_questions
        fallbacks.llm_used = any_llm_used
        fallbacks.llm_fallback_reason = None if any_llm_used else first_llm_error
        if any_llm_used:
            mode_effective = "full"

    fallbacks.template_question_count = sum(1 for q in questions if q.origin in ("template", "neutral_fallback"))
    total_ms = round((time.perf_counter() - t_total) * 1000, 3)

    return ReviewResponse(
        request_id=req.request_id,
        revision=req.revision,
        mode_requested=req.mode,
        mode_effective=mode_effective,
        evidence=evidence,
        conflicts=conflicts,
        dependencies=dependencies,
        open_decisions=open_decisions,
        questions=questions,
        draft_brief=draft_brief,
        checklist=checklist,
        ml_matches=ml_matches,
        fallbacks=fallbacks,
        latency_ms=LatencyMetrics(
            rules=rules_ms,
            ml=ml_ms,
            retrieval=retrieval_ms,
            llm=llm_ms,
            total=total_ms,
        ),
    )
