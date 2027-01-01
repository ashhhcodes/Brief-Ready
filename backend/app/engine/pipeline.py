"""Orchestrates Layer A (rules_only) and optional Layer B (rules_ml / full) with safe fallbacks."""

from __future__ import annotations

import time
from typing import List

from ..config import RULES_ONLY
from ..ml.generator import OllamaQuestionGenerator, draft_issue
from ..ml.matcher import LazyMiniLMMatcher
from ..ml.retriever import HybridRRFRetriever
from ..schemas import (
    FallbackFlags,
    GeneratedQuestionPayload,
    LatencyMetrics,
    MLMatchRecord,
    ModeType,
    QuestionItem,
    ReviewRequest,
    ReviewResponse,
)
from .brief_builder import build_brief_and_questions, get_template_question
from .conflicts import detect_conflicts
from .decisions import CONTACT_QUESTIONS, active_records
from .extractor import extract_evidence

_matcher = LazyMiniLMMatcher()
_retriever = HybridRRFRetriever()
_generator = OllamaQuestionGenerator()


def get_ml_status() -> tuple[bool, bool]:
    """Return (ml_loaded, ml_available) without triggering model downloads or loads."""
    if RULES_ONLY:
        return False, False
    return _matcher.is_loaded(), _matcher.is_available()


def check_ollama_health() -> bool:
    """Non-blocking health probe to local Ollama."""
    return not RULES_ONLY and _generator.is_reachable()


def warmup_models() -> tuple[bool, bool]:
    """Warm the same model instances used by /review, only on explicit startup."""
    if RULES_ONLY:
        return False, False
    try:
        _matcher.embed_texts(["Project requirements"])
        matcher_ready = True
    except Exception:
        matcher_ready = False
    try:
        generator_ready = _generator.warmup() is None
    except Exception:
        generator_ready = False
    return matcher_ready, generator_ready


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
    current = active_records(evidence)
    conflicts = detect_conflicts(current)
    draft_brief, checklist, dependencies, open_decisions, questions = build_brief_and_questions(
        current, conflicts
    )
    rules_ms = round((time.perf_counter() - t_rules) * 1000, 3)

    ml_ms = 0.0
    retrieval_ms = 0.0
    llm_ms = 0.0
    ml_matches: List[MLMatchRecord] = []
    fallbacks = FallbackFlags()
    mode_effective: ModeType = "rules_only"

    # Layer B.1: Optional lazy MiniLM paraphrase-to-field matching
    if RULES_ONLY and req.mode != "rules_only":
        fallbacks.ml_fallback_reason = "disabled_by_profile"
        if req.mode == "full":
            fallbacks.llm_fallback_reason = "disabled_by_profile"
    elif req.mode in ("rules_ml", "full"):
        t_ml = time.perf_counter()
        try:
            if req.mode == "full" and not unmatched_clauses:
                # Retrieval needs vectors even when Layer A recognised every clause.
                ml_used, ml_reason = active_matcher.ensure_loaded()
                matches = []
            else:
                matches, ml_used, ml_reason = active_matcher.match_clauses(unmatched_clauses)
        except Exception:
            # Optional components can fail. Never include exception text in a response.
            matches, ml_used, ml_reason = [], False, "matcher_unavailable"
        ml_ms = round((time.perf_counter() - t_ml) * 1000, 3)
        ml_matches = matches
        fallbacks.ml_used = ml_used
        fallbacks.ml_fallback_reason = ml_reason
        if ml_used:
            mode_effective = "rules_ml"

    # Layer B.2: Retrieval + optional Ollama structured phrasing for open fields
    if req.mode == "full" and not RULES_ONLY:
        t_ret = time.perf_counter()
        open_fields = {d.field_id for d in open_decisions}
        retrieved_by_field = {}
        def preserve(q: QuestionItem) -> bool:
            return (q.question in CONTACT_QUESTIONS or q.reason == "conflict"
                    or (q.field_id in ("features", "acceptance_criteria") and q.reason == "unclear"))

        for q in questions:
            if preserve(q):
                continue
            if q.reason != "conflict" and q.field_id in open_fields:
                ctx_text = " ".join(
                    e.quote for e in current if e.field_id == q.field_id and e.status == "unclear" and e.quote
                ) or q.question
                try:
                    hits, retrieval_mode = active_retriever.retrieve(
                        field_id=q.field_id,
                        query_text=ctx_text,
                        reason=q.reason,
                        open_fields=open_fields,
                        embed_fn=(active_matcher.embed_texts if fallbacks.ml_used else None),
                    )
                    hits = [h for h in hits if h.example.field_id == q.field_id
                            and q.reason in h.example.tags and "conflict" not in h.example.tags]
                except Exception:
                    hits, retrieval_mode = [], "keyword_only_fallback"
                if retrieval_mode == "keyword_only_fallback":
                    fallbacks.ml_fallback_reason = "semantic_retrieval_failed"
                retrieved_by_field[q.field_id] = hits
        retrieval_ms = round((time.perf_counter() - t_ret) * 1000, 3)

        t_llm = time.perf_counter()
        updated_questions: List[QuestionItem] = []
        any_llm_used = False
        last_call_seconds = 0.0
        first_llm_error: str | None = None

        for q in questions:
            hits = retrieved_by_field.get(q.field_id, [])
            if preserve(q):
                # Keep conflict questions strictly deterministic so both quotes stay verbatim
                updated_questions.append(q)
                continue
            if not hits:
                first_llm_error = first_llm_error or "weak_retrieval"
                updated_questions.append(q)
                continue
            remaining = 4.95 - (time.perf_counter() - t_llm)
            # Allow 50% variation in draft duration before attempting another call.
            # Preserve the template for every unattempted lower-ranked field.
            if remaining < 1.5 * last_call_seconds and any_llm_used:
                updated_questions.append(q)
                continue
            if remaining <= 0:
                first_llm_error = first_llm_error or "ollama_timeout"
                updated_questions.append(q)
                continue
            call_start = time.perf_counter()
            # Freeze the allowed IDs before calling the advisory model.
            allowed = frozenset(hit.example.id for hit in hits)
            try:
                generated, err = active_generator.generate_question(
                    field_id=q.field_id,
                    reason=q.reason,
                    open_fields=set(open_fields),
                    retrieved_examples=list(hits),
                    remaining_seconds=remaining,
                    client_context_summary=f"Field '{q.field_id}' is currently '{q.reason}'.",
                )
                if generated is not None:
                    generated = GeneratedQuestionPayload.model_validate(generated.model_dump())
                    question = generated.question.strip()
                    if (generated.field_id != q.field_id or len(generated.example_ids) != 1
                            or generated.example_ids[0] not in allowed
                            or not question.endswith("?") or question.count("?") != 1
                            or not question.isprintable() or draft_issue(question, q.field_id, q.reason)):
                        generated, err = None, "draft_rejected"
                else:
                    # Only expose known operational codes. A transport may include client text.
                    if err not in {"ollama_timeout", "malformed_json", "unknown_example_ids",
                                   "invalid_citations", "invalid_question", "schema_validation_failed",
                                   "mismatched_field_id", "closed_field_rejected", "off_topic_question",
                                   "unsupported_specifics", "unsupported_premise"}:
                        err = "generator_unavailable"
            except Exception:
                generated, err = None, "generator_unavailable"
            last_call_seconds = time.perf_counter() - call_start
            if last_call_seconds > remaining:
                generated, err = None, "ollama_timeout"
            if generated and any(
                old.question.casefold().strip() == generated.question.casefold().strip()
                for old in [*updated_questions, *questions] if old.id != q.id
            ):
                generated, err = None, "duplicate_question"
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
                            "example_ids": [],
                            "origin": "template",
                        }
                    )
                )

        llm_ms = round((time.perf_counter() - t_llm) * 1000, 3)
        questions = updated_questions
        fallbacks.llm_used = any_llm_used
        fallbacks.llm_fallback_reason = first_llm_error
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
