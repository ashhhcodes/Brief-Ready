"""Tests for Layer B lazy ML matcher gating, NumPy RRF math, and Ollama 5s/validation fallback."""

from __future__ import annotations

import json
from typing import List

import httpx
import numpy as np

from backend.app.engine.clause_splitter import Clause
from backend.app.engine.pipeline import run_review
from backend.app.ml.generator import OllamaQuestionGenerator
from backend.app.ml.matcher import LazyMiniLMMatcher
from backend.app.ml.retriever import HybridRRFRetriever, compute_rrf
from backend.app.schemas import ReviewRequest


def test_rrf_formula_exact_value() -> None:
    # RRF = 1 / (60 + keyword_rank) + 1 / (60 + semantic_rank)
    assert abs(compute_rrf(1, 2) - (1.0 / 61 + 1.0 / 62)) < 1e-9
    assert abs(compute_rrf(3, None) - (1.0 / 63)) < 1e-9


def test_close_top2_minilm_scores_route_to_needs_review() -> None:
    # Build deterministic embeddings where a clause lands nearly equidistant between field 0 and field 1
    dim = 11

    def fake_embed(texts: List[str]) -> np.ndarray:
        out = np.zeros((len(texts), dim), dtype=np.float32)
        for i, txt in enumerate(texts):
            if txt.startswith("AMBIGUOUS"):
                out[i, 0] = 0.71
                out[i, 1] = 0.70  # tiny margin (~0.01 < 0.06)
            else:
                out[i, i % dim] = 1.0
        return out

    matcher = LazyMiniLMMatcher(min_score=0.45, min_margin=0.06, embed_fn=fake_embed)
    clause = Clause(text="AMBIGUOUS statement", start=0, end=19, source_index=0, source_label="Original")
    results, used, reason = matcher.match_clauses([clause])

    assert used is True
    assert reason is None
    assert len(results) == 1
    assert results[0].top_score >= 0.45
    assert results[0].margin < 0.06
    assert results[0].accepted is False
    assert results[0].needs_review is True


def test_retriever_filters_to_open_fields_only_and_handles_weak_retrieval() -> None:
    retriever = HybridRRFRetriever()
    examples = retriever.load_examples()
    assert len(examples) == 30

    # Closed field must return empty
    hits, mode = retriever.retrieve(
        field_id="budget",
        query_text="approved budget ceiling",
        open_fields={"launch_date"},
    )
    assert hits == []
    assert mode == "field_closed"

    # Open field with matching tokens returns <= 3 hits strictly from that field
    hits, mode = retriever.retrieve(
        field_id="budget",
        query_text="approved budget ceiling estimate",
        open_fields={"budget"},
    )
    assert 1 <= len(hits) <= 3
    assert all(h.example.field_id == "budget" for h in hits)

    # Weak retrieval (no overlap, no embeddings) returns empty so caller emits neutral prompt
    weak_hits, weak_mode = retriever.retrieve(
        field_id="budget",
        query_text="zzzzqqqq xxxxvvvv",
        open_fields={"budget"},
    )
    assert weak_hits == []
    assert weak_mode == "weak_retrieval"


def test_ollama_timeout_malformed_json_unknown_ids_and_closed_field_all_fallback() -> None:
    retriever = HybridRRFRetriever()
    hits, _ = retriever.retrieve(
        field_id="budget",
        query_text="budget ceiling",
        open_fields={"budget"},
    )
    assert len(hits) >= 1

    # 1. Timeout > 5.0s
    def timeout_transport(_payload: dict, _timeout: float) -> dict:
        raise httpx.ReadTimeout("timed out after 5.0s")

    gen_timeout = OllamaQuestionGenerator(timeout_seconds=5.0, transport_fn=timeout_transport)
    res, err = gen_timeout.generate_question(
        field_id="budget",
        reason="missing",
        open_fields={"budget"},
        retrieved_examples=hits,
        client_context_summary="budget missing",
    )
    assert res is None
    assert err == "ollama_timeout"

    # 2. Malformed JSON
    gen_bad_json = OllamaQuestionGenerator(
        transport_fn=lambda _p, _t: {"message": {"content": "{not valid json"}}
    )
    res, err = gen_bad_json.generate_question(
        field_id="budget",
        reason="missing",
        open_fields={"budget"},
        retrieved_examples=hits,
        client_context_summary="budget missing",
    )
    assert res is None
    assert err == "malformed_json"

    # 3. Unknown example_ids rejected
    gen_unknown_id = OllamaQuestionGenerator(
        transport_fn=lambda _p, _t: {
            "message": {
                "content": json.dumps(
                    {
                        "field_id": "budget",
                        "example_ids": ["ex-999-fake"],
                        "question": "What is your budget range?",
                    }
                )
            }
        }
    )
    res, err = gen_unknown_id.generate_question(
        field_id="budget",
        reason="missing",
        open_fields={"budget"},
        retrieved_examples=hits,
        client_context_summary="budget missing",
    )
    assert res is None
    assert err == "unknown_example_ids"

    # 4. Closed field rejected
    gen_closed = OllamaQuestionGenerator(
        transport_fn=lambda _p, _t: {
            "message": {
                "content": json.dumps(
                    {
                        "field_id": "pages",
                        "example_ids": [],
                        "question": "Which pages do you want?",
                    }
                )
            }
        }
    )
    res, err = gen_closed.generate_question(
        field_id="budget",
        reason="missing",
        open_fields={"budget"},
        retrieved_examples=hits,
        client_context_summary="budget missing",
    )
    assert res is None
    assert err == "closed_field_rejected"


def test_full_mode_gracefully_falls_back_to_templates_when_ollama_fails() -> None:
    def failing_transport(_payload: dict, _timeout: float) -> dict:
        raise httpx.ConnectError("Ollama stopped")

    req = ReviewRequest(
        request_id="req-fb-1",
        revision=1,
        original_text="We need Home, Menu, and Contact pages.",
        replies=[],
        mode="full",
    )
    resp = run_review(
        req,
        matcher=LazyMiniLMMatcher(model_name="missing-local-model"),
        generator=OllamaQuestionGenerator(transport_fn=failing_transport),
    )
    assert resp.mode_requested == "full"
    assert resp.mode_effective == "rules_only"
    assert resp.fallbacks.llm_used is False
    assert resp.fallbacks.llm_fallback_reason is not None
    assert len(resp.questions) <= 5
    # Brief and confirmed pages are preserved despite Ollama failure
    pages_brief = next(b for b in resp.draft_brief if b.field_id == "pages")
    assert pages_brief.status == "confirmed"
