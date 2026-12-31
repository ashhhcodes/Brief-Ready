"""Fresh behavioural checks. No model downloads or frozen fixtures."""

import json

import numpy as np
import pytest

from backend.app.engine.pipeline import run_review
from backend.app.ml.generator import OllamaQuestionGenerator
from backend.app.ml.retriever import HybridRRFRetriever
from backend.app.schemas import ReviewRequest


def review(text, *replies):
    return run_review(
        ReviewRequest(
            request_id="research", revision=1 + len(replies), original_text=text, replies=list(replies)
        )
    )


@pytest.mark.parametrize(
    "text",
    [
        "Add search but no blog.",
        "No blog but add search.",
        "📌 Add search, no blog.",
        "Add search and without a blog.",
    ],
)
def test_scope_is_local(text):
    result = review(text)
    assert {e.value for e in result.evidence if e.status == "confirmed"} == {"search"}
    assert {e.value for e in result.evidence if e.status == "excluded"} == {"blog"}
    for e in result.evidence:
        if e.span:
            assert text[e.span.start : e.span.end] == e.quote


@pytest.mark.parametrize(
    "text", ["Add search and maybe a blog.", "Maybe a blog. Add search.", "Add search, possibly a blog."]
)
def test_tentative_action_stays_open(text):
    result = review(text)
    assert all("blog" not in t.title for t in result.checklist)
    assert any("search" in t.title for t in result.checklist)
    assert any("blog" in q.question and "search" not in q.question for q in result.questions)
    assert any(d.field_id == "features" and d.reason == "unclear" for d in result.open_decisions)


def test_contact_question_and_tentative_feature_coexist():
    r = review("Build Home and Contact. Maybe add search.")
    assert {q.reason for q in r.questions if q.field_id == "features"} == {"missing", "unclear"}
    assert len({(q.field_id, q.reason) for q in r.questions}) == len(r.questions) <= 5


def test_reply_closes_tentative_feature():
    r = review("Add a blog. Maybe add search.", "Add search.")
    assert not any(q.field_id == "features" for q in r.questions)


@pytest.mark.parametrize(
    "first,second",
    [
        ("No online checkout.", "Add checkout."),
        ("Add online checkout.", "No checkout."),
        ("Add live chat.", "No live chat widget."),
    ],
)
def test_alias_conflict_in_both_directions(first, second):
    r = review(first, second)
    assert r.questions[0].reason == "conflict"
    assert any(t.status == "suspended" for t in r.checklist)


def test_unrelated_exclusion_and_feature_are_compatible():
    r = review("No checkout.", "Add search.")
    assert not r.conflicts
    assert r.checklist[0].status == "proposed"


def test_condition_preserved():
    assert not review("If the board agrees, no checkout.").checklist
    assert not review("If approved, add search and a blog.").checklist


@pytest.mark.parametrize("field", ["launch_date", "owner", "budget", "exclusions", "features"])
def test_retrieval_filters_before_fusion(field):
    hits, _ = HybridRRFRetriever().retrieve(
        field_id=field,
        open_fields={field},
        reason="missing",
        query_text="two conflicting dates and names",
        embed_fn=lambda texts: np.ones((len(texts), 3)),
    )
    assert hits
    assert all("missing" in h.example.tags and "conflict" not in h.example.tags for h in hits)


def test_no_lexical_vote_for_unmatched_text():
    hits, _ = HybridRRFRetriever().retrieve(
        field_id="owner",
        open_fields={"owner"},
        reason="missing",
        query_text="zzzzxy",
        embed_fn=lambda texts: np.ones((len(texts), 3)),
    )
    assert hits[0].keyword_rank is None
    assert hits[0].rrf_score == pytest.approx(1 / 61, abs=1e-6)


@pytest.mark.parametrize(
    "text,expected",
    [
        ("Is the budget ₹90,000?", "unsupported_specifics"),
        ("Who will approve the website?", "off_topic_question"),
        ("Which conflicting budget is correct?", "unsupported_premise"),
        ("What spending limit should we use?", None),
    ],
)
def test_valid_citation_is_insufficient(text, expected):
    hits, _ = HybridRRFRetriever().retrieve(
        field_id="budget", open_fields={"budget"}, query_text="budget", reason="missing"
    )

    def transport(payload, timeout):
        return {
            "message": {
                "content": json.dumps(
                    dict(field_id="budget", example_ids=[hits[0].example.id], question=text)
                )
            }
        }

    gen = OllamaQuestionGenerator(transport_fn=transport)
    try:
        draft, reason = gen.generate_question(
            field_id="budget",
            reason="missing",
            open_fields={"budget"},
            retrieved_examples=hits,
            client_context_summary="missing",
        )
    finally:
        gen.close()
    assert reason == expected
    assert bool(draft) == (expected is None)


def test_feature_contrast_groups():
    from eval.contrast_review import measure

    result = measure()
    assert result["consistent_groups"] == result["groups"] == 6, result


@pytest.mark.parametrize("text", [
    "If approved, add search and skip blog.",
    "Maybe add search, not a blog.",
    "Add search, not required.",
    "Add search and perhaps a blog if approved.",
    "Add search, not a blog?",
    "❌ Add search, not a blog.",
])
def test_no_new_commitment_from_qualified_pair(text):
    assert not review(text).checklist


def test_reply_pair_preserves_its_own_source():
    reply = "📌 Please include a blog, not the newsletter."
    r = review("Home page.", reply)
    rows = [e for e in r.evidence if e.source_index == 1]
    assert {(e.status, e.value) for e in rows} == {("confirmed", "blog"), ("excluded", "newsletter")}
    assert all(reply[e.span.start:e.span.end] == e.quote for e in rows)
