"""Tests for R1/R2/R3 conflicts, tentative-change suspension, negation, and conditions."""

from __future__ import annotations

from backend.app.engine.pipeline import run_review
from backend.app.schemas import ReviewRequest


def test_tentative_r3_date_does_not_overwrite_confirmed_r2_date_and_suspends_task() -> None:
    req = ReviewRequest(
        request_id="req-cf-1",
        revision=3,
        original_text="We need Home, Menu, and Contact pages.",
        replies=[
            {"label": "R1", "text": "Owner is Priya."},
            {"label": "R2", "text": "Go live on 12 May 2027."},
            {"label": "R3", "text": "Maybe 17 May instead."},
        ],
        mode="rules_only",
    )
    resp = run_review(req)

    # Conflict recorded with BOTH quotes side by side
    date_conflicts = [c for c in resp.conflicts if c.field_id == "launch_date"]
    assert len(date_conflicts) == 1
    cf = date_conflicts[0]
    assert cf.kind == "tentative_change"
    assert "12 May 2027" in cf.existing_quote
    assert "Maybe 17 May instead" in cf.incoming_quote
    assert cf.existing_source_index == 2
    assert cf.incoming_source_index == 3

    # Confirmed R2 evidence still intact alongside unclear R3 evidence
    date_recs = [e for e in resp.evidence if e.field_id == "launch_date" and e.status != "missing"]
    assert any(r.status == "confirmed" and r.source_index == 2 for r in date_recs)
    assert any(r.status == "unclear" and r.source_index == 3 for r in date_recs)

    # Dependent task is suspended and dependency link references source_index 2
    launch_tasks = [t for t in resp.checklist if t.field_id == "launch_date"]
    assert len(launch_tasks) == 1
    assert launch_tasks[0].status == "suspended"
    assert launch_tasks[0].approved_by_human is False

    deps = [d for d in resp.dependencies if d.field_id == "launch_date"]
    assert len(deps) == 1
    assert deps[0].source_index == 2
    assert launch_tasks[0].id in deps[0].affected_task_ids

    # Draft brief shows To be confirmed until human resolves
    brief_date = next(b for b in resp.draft_brief if b.field_id == "launch_date")
    assert brief_date.text == "To be confirmed"


def test_negation_stays_attached_and_creates_excluded_not_task() -> None:
    req = ReviewRequest(
        request_id="req-neg-1",
        revision=1,
        original_text="We need Home, Menu, and Hours pages without user accounts or newsletter popups. Don't include a blog.",
        replies=[],
        mode="rules_only",
    )
    resp = run_review(req)

    excl = [e for e in resp.evidence if e.status == "excluded"]
    assert len(excl) == 2
    assert all(e.has_negation is True and e.quote is not None for e in excl)
    assert any("without" in (e.quote or "").lower() for e in excl)
    assert any("don't" in (e.quote or "").lower() for e in excl)

    # Excluded features must NEVER show up as checklist tasks
    task_titles = " ".join(t.title.lower() for t in resp.checklist)
    assert "blog" not in task_titles
    assert "user accounts" not in task_titles
    assert "newsletter" not in task_titles


def test_conditional_feature_is_unclear_and_not_promoted_to_task() -> None:
    req = ReviewRequest(
        request_id="req-cond-1",
        revision=1,
        original_text="We need Home, About, and Services. If the board approves funding, we might add a booking portal.",
        replies=[],
        mode="rules_only",
    )
    resp = run_review(req)

    feat_recs = [e for e in resp.evidence if e.field_id == "features"]
    assert len(feat_recs) == 1
    assert feat_recs[0].status == "unclear"
    assert feat_recs[0].has_condition is True
    assert "if" in (feat_recs[0].quote or "").lower()
    # Must NOT become a checklist task
    assert all("booking" not in t.title.lower() for t in resp.checklist)


def test_scope_reversal_conflict_detected() -> None:
    req = ReviewRequest(
        request_id="req-rev-1",
        revision=2,
        original_text="Website with Home, Classes, and About.",
        replies=[
            {"label": "R1", "text": "No blog for launch."},
            {"label": "R2", "text": "Actually let's add a blog after all."},
        ],
        mode="rules_only",
    )
    resp = run_review(req)
    assert any(c.kind == "scope_reversal" for c in resp.conflicts)


def test_direct_owner_contradiction_detected() -> None:
    req = ReviewRequest(
        request_id="req-own-1",
        revision=2,
        original_text="Launch date is 10 September 2027.",
        replies=[
            {"label": "R1", "text": "Owner is Farah."},
            {"label": "R2", "text": "Owner is actually Vikram now."},
        ],
        mode="rules_only",
    )
    resp = run_review(req)
    owner_cfs = [c for c in resp.conflicts if c.field_id == "owner"]
    assert len(owner_cfs) == 1
