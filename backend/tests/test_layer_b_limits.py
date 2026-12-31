"""Offline tests for token boundaries, fallback, validation and request budgets."""
import json
import time
from threading import Event

import numpy as np
import pytest

from backend.app.engine.clause_splitter import Clause
from backend.app.engine.pipeline import run_review
from backend.app.ml.matcher import LazyMiniLMMatcher
from backend.app.ml.generator import OllamaQuestionGenerator
from backend.app.ml.retriever import HybridRRFRetriever
from backend.app.schemas import ReviewRequest


class FakeEncoder:
    max_seq_length = 256

    def tokenizer(self, texts, **options):
        assert options["truncation"] is False
        return {"input_ids": [[0] * (len(t.split()) + 2) for t in texts]}

    def encode(self, texts, **options):
        return np.ones((len(texts), 3), dtype=np.float32)


def test_piece_limit_includes_special_tokens():
    matcher = LazyMiniLMMatcher()
    matcher._model = FakeEncoder()
    assert matcher.embed_texts(["site " * 254]).shape == (1, 3)
    text = "site " * 254 + "unless"
    result, used, reason = matcher.match_clauses([Clause(text, 0, len(text), 0, "R1")])
    assert not used and not result and reason == "minilm_sequence_too_long"


def ask(gen):
    hits, _ = HybridRRFRetriever().retrieve(
        field_id="budget", query_text="budget", open_fields={"budget"}
    )
    return gen.generate_question(
        field_id="budget", reason="missing", open_fields={"budget"},
        retrieved_examples=hits, client_context_summary="budget missing",
    )


def test_stalled_transport_cannot_block_second_review():
    gate = Event()
    gen = OllamaQuestionGenerator(timeout_seconds=0.05, transport_fn=lambda *_: gate.wait(2))
    try:
        start = time.monotonic()
        assert ask(gen) == (None, "ollama_timeout")
        assert ask(gen) == (None, "ollama_timeout")
        assert time.monotonic() - start < 1
    finally:
        gate.set()
        gen.close()


@pytest.mark.parametrize("question,cite,expected", [
    ("What budget is available?", True, None),
    ("What budget is available?", False, "invalid_citations"),
    ("Include more work.", True, "invalid_question"),
])
def test_question_and_citation_validation(question, cite, expected):
    def transport(payload, timeout):
        assert timeout <= 5
        item = payload["format"]["properties"]["example_ids"]["items"]["enum"][0]
        return {"message": {"content": json.dumps({
            "field_id": "budget", "example_ids": [item] if cite else [], "question": question
        })}}
    gen = OllamaQuestionGenerator(transport_fn=transport)
    try:
        result, err = ask(gen)
        assert err == expected
        assert bool(result) == (expected is None)
    finally:
        gen.close()


def test_nonlocal_model_endpoint_is_rejected():
    gen = OllamaQuestionGenerator(base_url="https://example.org")
    assert not gen.is_reachable()
    gen.close()


def test_template_fallback_preserves_questions_and_conflict_evidence():
    req = ReviewRequest(request_id="revisions", revision=2, original_text="Owner is Anil.",
                        replies=[{"text": "Owner is Rina.", "label": "R2"}], mode="full")
    gen = OllamaQuestionGenerator(transport_fn=lambda *_: {})
    result = run_review(req, generator=gen, matcher=LazyMiniLMMatcher(
        embed_fn=lambda texts: np.ones((len(texts), 2))
    ))
    gen.close()
    base = run_review(req.model_copy(update={"mode": "rules_only"}))
    assert [q.question for q in result.questions] == [q.question for q in base.questions]
    assert result.questions[0].reason == "conflict"
    assert result.fallbacks.llm_fallback_reason


def test_secondary_draft_needs_time_margin(monkeypatch):
    from types import SimpleNamespace
    from backend.app.engine import pipeline
    from backend.app.schemas import GeneratedQuestionPayload

    clock = [0.0]
    calls = []
    monkeypatch.setattr(pipeline, "time", SimpleNamespace(perf_counter=lambda: clock[0]))

    def generate(**kwargs):
        calls.append(kwargs["field_id"])
        clock[0] += 2.2  # 2.75 seconds remain, too little for a longer second draft.
        return GeneratedQuestionPayload(
            field_id=kwargs["field_id"],
            example_ids=[kwargs["retrieved_examples"][0].example.id],
            question="Which date should we target for launch?",
        ), None

    req = ReviewRequest(request_id="timing", revision=1, original_text="Add search.", mode="full")
    matcher = LazyMiniLMMatcher(embed_fn=lambda texts: np.ones((len(texts), 3)))
    result = run_review(req, matcher=matcher, generator=SimpleNamespace(generate_question=generate))
    assert calls == ["launch_date"]
    assert result.questions[0].origin == "ollama"
    assert len(result.questions) > 1
    assert all(q.origin == "template" for q in result.questions[1:])
