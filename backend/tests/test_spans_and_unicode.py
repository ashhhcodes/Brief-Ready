"""Exact substring, Python Unicode code-point emoji offset, repeated quote, and missing=null tests."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from backend.app.engine.extractor import extract_evidence
from backend.app.schemas import EvidenceRecord, Span


def test_exact_spans_with_leading_and_inline_emojis() -> None:
    original = "🚀🎯 Build Home, Menu, and Contact pages. 📅 Go live on 12 May 2027. ❌ No online checkout."
    sources = [(0, "Original", original)]
    records, _ = extract_evidence(sources)

    non_missing = [r for r in records if r.status != "missing"]
    assert len(non_missing) >= 3

    for rec in non_missing:
        assert rec.span is not None
        assert rec.quote is not None
        assert rec.source_index == 0
        # Canonical Python Unicode code-point slice invariant
        assert original[rec.span.start : rec.span.end] == rec.quote

    # Confirm emoji shifts UTF-16 length differently from Python code-point length
    date_rec = next(r for r in records if r.field_id == "launch_date")
    assert date_rec.span is not None
    assert date_rec.quote is not None
    assert "12 May 2027" in date_rec.quote
    prefix = original[: date_rec.span.start]
    utf16_start = len(prefix.encode("utf-16-le")) // 2
    assert utf16_start > date_rec.span.start


def test_repeated_identical_quotes_keep_distinct_exact_offsets() -> None:
    reply_text = "No blog. No blog."
    sources = [(0, "Original", "Pages: Home, Contact."), (1, "R1", reply_text)]
    records, _ = extract_evidence(sources)

    excl_recs = [r for r in records if r.field_id == "exclusions" and r.source_index == 1]
    assert len(excl_recs) == 2
    assert excl_recs[0].quote == excl_recs[1].quote == "No blog"
    assert excl_recs[0].span != excl_recs[1].span
    assert excl_recs[0].span == Span(start=0, end=7)
    assert excl_recs[1].span == Span(start=9, end=16)


def test_missing_fields_strictly_have_null_quote_span_and_source() -> None:
    sources = [(0, "Original", "We need Home, About, and Contact pages.")]
    records, _ = extract_evidence(sources)

    missing_recs = [r for r in records if r.status == "missing"]
    assert len(missing_recs) > 0
    for rec in missing_recs:
        assert rec.quote is None
        assert rec.span is None
        assert rec.source_index is None


def test_schema_rejects_missing_with_quote_and_confirmed_without_span() -> None:
    with pytest.raises(ValidationError):
        EvidenceRecord(
            id="bad-1",
            field_id="budget",
            status="missing",
            quote="should be null",
            span=None,
            source_index=None,
        )

    with pytest.raises(ValidationError):
        EvidenceRecord(
            id="bad-2",
            field_id="pages",
            status="confirmed",
            quote="Home, About",
            span=None,
            source_index=0,
        )
