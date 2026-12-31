"""Tests for POST /check deterministic scope guard, stale revisions, and span integrity."""

from __future__ import annotations

from backend.app.engine.pipeline import run_review
from backend.app.engine.verifier import run_check
from backend.app.schemas import CheckItem, CheckRequest, EvidenceRecord, ReviewRequest, Span


def test_blocks_unapproved_contact_form_when_contact_only_names_a_page() -> None:
    original = "We need a website with Home, Menu, and Contact. No online checkout."
    rev = run_review(
        ReviewRequest(request_id="r1", revision=1, original_text=original, replies=[], mode="rules_only")
    )
    pages_ev = next(e for e in rev.evidence if e.field_id == "pages")

    chk = run_check(
        CheckRequest(
            request_id="c1",
            revision=1,
            latest_revision=1,
            original_text=original,
            replies=[],
            evidence=rev.evidence,
            conflicts=rev.conflicts,
            items=[
                CheckItem(
                    id="edit-1",
                    field_id="pages",
                    text="Build a contact form",
                    evidence_ids=[pages_ev.id],
                    cited_revision=1,
                    human_approved=False,
                )
            ],
        )
    )
    assert chk.passed is False
    codes = {f.code for f in chk.findings}
    assert "UNAPPROVED_SCOPE_ADDITION" in codes


def test_blocks_excluded_scope_added_as_task() -> None:
    original = "We need Home, Menu, and Contact. No online checkout."
    rev = run_review(
        ReviewRequest(request_id="r2", revision=1, original_text=original, replies=[], mode="rules_only")
    )
    pages_ev = next(e for e in rev.evidence if e.field_id == "pages")

    chk = run_check(
        CheckRequest(
            request_id="c2",
            revision=1,
            latest_revision=1,
            original_text=original,
            replies=[],
            evidence=rev.evidence,
            conflicts=rev.conflicts,
            items=[
                CheckItem(
                    id="edit-excl",
                    field_id="features",
                    text="Add online checkout",
                    evidence_ids=[pages_ev.id],
                    cited_revision=1,
                )
            ],
        )
    )
    assert chk.passed is False
    assert any(f.code == "EXCLUDED_SCOPE" for f in chk.findings)


def test_blocks_stale_revision_and_open_conflict() -> None:
    original = "We need Home and Contact."
    replies = [
        {"label": "R1", "text": "Go live on 12 May 2027."},
        {"label": "R2", "text": "Maybe 17 May instead."},
    ]
    rev = run_review(
        ReviewRequest(request_id="r3", revision=2, original_text=original, replies=replies, mode="rules_only")
    )
    date_ev = next(e for e in rev.evidence if e.field_id == "launch_date" and e.status == "confirmed")

    chk = run_check(
        CheckRequest(
            request_id="c3",
            revision=2,
            latest_revision=3,  # newer revision exists!
            original_text=original,
            replies=replies,
            evidence=rev.evidence,
            conflicts=rev.conflicts,
            items=[
                CheckItem(
                    id="edit-date",
                    field_id="launch_date",
                    text="Go live on 12 May 2027",
                    evidence_ids=[date_ev.id],
                    cited_revision=2,
                    human_approved=True,
                )
            ],
        )
    )
    assert chk.passed is False
    codes = {f.code for f in chk.findings}
    assert "STALE_REVISION" in codes
    assert "OPEN_CONFLICT" in codes


def test_blocks_tampered_span_offset() -> None:
    original = "We need Home and Contact."
    bad_ev = EvidenceRecord(
        id="ev-tampered",
        field_id="pages",
        status="confirmed",
        value="Home, Contact",
        quote="Home and Contact",
        span=Span(start=0, end=16),  # wrong substring!
        source_index=0,
        source_label="Original",
    )
    chk = run_check(
        CheckRequest(
            request_id="c4",
            revision=1,
            latest_revision=1,
            original_text=original,
            replies=[],
            evidence=[bad_ev],
            conflicts=[],
            items=[],
        )
    )
    assert chk.passed is False
    assert any(f.code == "INVALID_SPAN" for f in chk.findings)


def test_allows_grounded_approved_item_and_to_be_confirmed() -> None:
    original = "We need Home, Menu, and Contact pages."
    rev = run_review(
        ReviewRequest(request_id="r5", revision=1, original_text=original, replies=[], mode="rules_only")
    )
    pages_ev = next(e for e in rev.evidence if e.field_id == "pages")

    chk = run_check(
        CheckRequest(
            request_id="c5",
            revision=1,
            latest_revision=1,
            original_text=original,
            replies=[],
            evidence=rev.evidence,
            conflicts=rev.conflicts,
            items=[
                CheckItem(
                    id="ok-1",
                    field_id="pages",
                    text="Pages: Home, Menu, Contact",
                    evidence_ids=[pages_ev.id],
                    cited_revision=1,
                    human_approved=True,
                ),
                CheckItem(
                    id="ok-2",
                    field_id="budget",
                    text="To be confirmed",
                    evidence_ids=[],
                    cited_revision=1,
                    human_approved=False,
                ),
            ],
        )
    )
    assert chk.passed is True
    assert chk.blocked_count == 0
