"""Synthetic regressions independent of the evaluation corpus."""
from backend.app.engine.pipeline import run_review
from backend.app.schemas import ReviewRequest


def review(text):
    return run_review(ReviewRequest(request_id="rank", original_text=text, revision=1, mode="rules_only"))


def test_missing_core_beats_style_and_optional_integration():
    result = review("A sleek website. Maybe add Zapier.")
    assert [q.field_id for q in result.questions[:3]] == ["launch_date", "owner", "pages"]


def test_tentative_functionality_still_surfaces():
    result = review("Maybe add a contact form.")
    assert "features" in {q.field_id for q in result.questions[:3]}
    assert not result.checklist


def test_inline_exclusions_are_not_positive_evidence():
    result = review("We need Home and About pages without Stripe or photos.")
    assert {r.field_id for r in result.evidence if r.status == "confirmed"} == {"pages"}
    assert any(r.status == "excluded" for r in result.evidence)


def test_vague_deadline_and_explicit_approver():
    result = review("Approver: Nisha. Launch ASAP.")
    assert any(r.status == "unclear" and r.field_id == "launch_date" for r in result.evidence)
    assert any(r.value == "Nisha" and r.field_id == "owner" for r in result.evidence)


def test_incidental_reference_is_not_an_audience_or_asset():
    result = review("Our photographer met the customers.")
    assert not result.checklist


def test_site_authority_has_a_specific_decision():
    result = review("Riya Shah has the final say on our homepage.")
    assert any(e.field_id == "owner" and e.value == "Riya Shah" and e.status == "confirmed"
               for e in result.evidence)
    for text in ("Dev calls the shots on catering.", "Maybe Dev makes the final call on launch.",
                 "Who has the final say on the website?", "She has the final say on design.", "Riya has the final say on site maintenance."):
        assert not any(e.field_id == "owner" and e.status == "confirmed" for e in review(text).evidence)


def test_readership_preserves_location_and_modality():
    for modal, status in (("will", "confirmed"), ("may", "unclear"), ("might", "unclear"),
                          ("should", "unclear"), ("would", "unclear")):
        text = f"Primarily local teachers from New Delhi {modal} use our site."
        row = next(e for e in review(text).evidence if e.field_id == "audience")
        assert row.status == status
        assert row.value == "local teachers from New Delhi"
        assert text[row.span.start:row.span.end] == row.quote


def test_incidental_and_negated_readership_do_not_authorize_work():
    for text in ("Students will read the contract.", "Parents will not use it.",
                 "If funded, customers will visit our site.", "Members will browse it?"):
        assert not any(e.field_id == "audience" and e.status == "confirmed" for e in review(text).evidence)
