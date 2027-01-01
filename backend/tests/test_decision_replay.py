"""Independent scenario suite added after the original benchmark freeze."""

import pytest
from fastapi.testclient import TestClient

from backend.app.main import app

client = TestClient(app)


def review(text, *replies):
    payload = dict(
        request_id="walkthrough", revision=1 + len(replies), original_text=text, replies=list(replies)
    )
    res = client.post("/review", json={**payload, "mode": "rules_only"})
    assert res.status_code == 200
    return {**payload, **res.json()}


def check(r, field, text, evidence=None, *, approved=True, conflicts=None):
    rows = (
        evidence
        if evidence is not None
        else [e for e in r["evidence"] if e["field_id"] == field and e["status"] != "missing"]
    )
    payload = {k: r[k] for k in ("request_id", "revision", "original_text", "replies")}
    payload.update(
        latest_revision=r["revision"],
        evidence=rows,
        conflicts=r["conflicts"] if conflicts is None else conflicts,
        items=[
            dict(
                id="item",
                field_id=field,
                text=text,
                cited_revision=r["revision"],
                human_approved=approved,
                evidence_ids=[e["id"] for e in rows],
            )
        ],
    )
    res = client.post("/check", json=payload)
    assert res.status_code == 200
    return res.json()


@pytest.mark.parametrize(
    "source,field,edit",
    [
        ("Budget is $3,200.", "budget", "Budget: $32,000"),
        ("Owner is Kavya.", "owner", "Owner: Neil"),
        ("Launch on 4 June 2028.", "launch_date", "Launch on 14 June 2028"),
        ("We need Home and Menu.", "pages", "Pages: Home, Menu, Careers"),
        ("Add a blog.", "features", "Add a blog with automatic moderation"),
        ("Maybe add live chat.", "features", "Add live chat"),
        ("No checkout.", "exclusions", "Add checkout"),
    ],
)
def test_real_quote_cannot_support_a_different_commitment(source, field, edit):
    assert not check(review(source), field, edit)["passed"]


def test_value_changed_behind_a_correct_span():
    r = review("Owner is Kavya.")
    ev = next(e for e in r["evidence"] if e["field_id"] == "owner")
    assert not check(r, "owner", "Owner: Neil", [{**ev, "value": "Neil"}])["passed"]


def test_exclusion_record_alone_never_crashes_or_authorizes_feature():
    r = review("No checkout.")
    rows = [e for e in r["evidence"] if e["status"] == "excluded"]
    assert not check(r, "features", "Build a contact form", rows)["passed"]


def test_omitted_conflict_does_not_restore_old_commitment():
    r = review("Owner is Kavya.", "Owner is Neil.")
    assert not check(r, "owner", "Owner: Kavya", conflicts=[])["passed"]


def test_reversal_suspends_affected_task_and_keeps_page_work():
    r = review("We need Home and About. Add a blog.", "No blog.")
    assert {t["field_id"]: t["status"] for t in r["checklist"]} == {
        "pages": "proposed",
        "features": "suspended",
    }
    assert r["questions"][0]["reason"] == "conflict"
    assert check(r, "pages", "Pages: Home, About")["passed"]


def test_contact_decision_forks_and_undo():
    text = "We need Home and Contact. Owner is Mira."
    base = review(text)
    assert "contact" in base["questions"][0]["question"].lower()
    email = review(text, "Display the email address only.")
    assert check(email, "features", "Display the email address only.")["passed"]
    assert not check(email, "features", "Build a contact form")["passed"]
    form = review(text, "Build a contact form.")
    assert check(form, "features", "Build a contact form")["passed"]
    assert any("fields" in q["question"].lower() for q in form["questions"])
    assert review(text)["questions"] == base["questions"]


@pytest.mark.parametrize(
    "source",
    ["Launch on 31 February 2027.", "Launch on 5 May or 6 May.", "The logo is due 22 March 2028."],
)
def test_dates_that_are_not_a_firm_launch(source):
    assert not any(t["field_id"] == "launch_date" for t in review(source)["checklist"])


def test_local_currency_and_amount_range():
    assert check(review("Budget is ₹55,000."), "budget", "₹55,000")["passed"]
    assert not any(t["field_id"] == "budget" for t in review("Budget is $500 to $900.")["checklist"])


def test_explicit_final_launch_reopens_on_undo():
    history = ["Launch on 9 July 2028.", "Maybe 11 July 2028 instead."]
    r = review(*history, "Final launch date is 12 July 2028.")
    task = next(t for t in r["checklist"] if t["field_id"] == "launch_date")
    assert task["status"] == "proposed" and not task["approved_by_human"]
    assert "12 July" in task["title"] and task["source_index"] == 2
    assert not check(r, "launch_date", "9 July 2028")["passed"]
    current = [e for e in r["evidence"] if e["id"] in task["evidence_ids"]]
    previous = [e for e in r["evidence"] if e["source_index"] == 0]
    assert not check(r, "launch_date", "9 July 2028", previous)["passed"]
    assert check(r, "launch_date", "12 July 2028", current)["passed"]
    assert review(*history)["questions"][0]["reason"] == "conflict"


def test_final_date_reply_supersedes_conflict_and_delete_reopens_it():
    original = "Build Home and Contact."
    replies = [
        "Launch ASAP.",
        "Go live on 12 May 2027.",
        "Maybe 17 May instead.",
        "Final date is 17 May 2027.",
    ]

    tentative = review(original, *replies[:3])
    tentative_conflicts = [c for c in tentative["conflicts"] if c["field_id"] == "launch_date"]
    assert len(tentative_conflicts) == 1
    assert tentative_conflicts[0]["kind"] == "tentative_change"
    assert tentative_conflicts[0]["existing_source_index"] == 2
    assert tentative_conflicts[0]["incoming_source_index"] == 3
    tentative_task = next(t for t in tentative["checklist"] if t["field_id"] == "launch_date")
    assert tentative_task["status"] == "suspended"

    final = review(original, *replies)
    assert not [c for c in final["conflicts"] if c["field_id"] == "launch_date"]
    final_task = next(t for t in final["checklist"] if t["field_id"] == "launch_date")
    assert final_task["status"] == "proposed" and not final_task["approved_by_human"]
    assert "17 May 2027" in final_task["title"]
    assert final_task["source_index"] == 4
    final_evidence = [e for e in final["evidence"] if e["id"] in final_task["evidence_ids"]]
    assert len(final_evidence) == 1
    assert final_evidence[0]["source_index"] == 4
    assert final_evidence[0]["quote"] == "Final date is 17 May 2027"

    confirmation = check(final, "launch_date", final_task["title"], final_evidence, approved=False)
    assert confirmation["passed"] is True
    assert [f["code"] for f in confirmation["findings"]] == ["NEEDS_HUMAN_APPROVAL"]
    approval = check(final, "launch_date", final_task["title"], final_evidence, approved=True)
    assert approval["passed"] is True
    assert not approval["findings"]

    # Deleting R4 restores the R2/R3 conflict; evidence from removed R4 is no longer valid.
    reopened = review(original, *replies[:3])
    reopened_conflicts = [c for c in reopened["conflicts"] if c["field_id"] == "launch_date"]
    assert len(reopened_conflicts) == 1
    assert reopened_conflicts[0]["kind"] == "tentative_change"
    reopened_task = next(t for t in reopened["checklist"] if t["field_id"] == "launch_date")
    assert reopened_task["status"] == "suspended"
    stale = check(reopened, "launch_date", final_task["title"], final_evidence, approved=True)
    assert stale["passed"] is False
    assert any(f["code"] in {"OPEN_CONFLICT", "INVALID_SPAN", "UNGROUNDED_ITEM"} for f in stale["findings"])


def test_only_request_missing_form_details_then_close():
    start = ["Build Home and Contact.", "Build a contact form."]
    r = review(*start, "Fields: name and email.")
    assert "receive" in r["questions"][0]["question"]
    assert "fields" not in r["questions"][0]["question"]
    r = review(*start, "Fields: name and email.", "Send submissions to sales@example.org.")
    assert not any(d["field_id"] == "features" for d in r["open_decisions"])
    task = next(t for t in r["checklist"] if t["field_id"] == "features")
    assert len(task["evidence_ids"]) == 3
    assert check(r, "features", task["title"])["passed"]
    assert not check(r, "features", task["title"].replace("sales@", "billing@"))["passed"]


def test_email_only_suspends_form_until_decision_is_resolved():
    r = review("Build Home and Contact.", "Display the email address only.", "Add a contact form.")
    assert r["questions"][0]["reason"] == "conflict"
    assert any(t["field_id"] == "features" and t["status"] == "suspended" for t in r["checklist"])
    assert not check(r, "features", "Add a contact form", conflicts=[])["passed"]


def test_equivalent_date_formats_do_not_create_conflicts():
    r = review("Launch on 1st June 2028.", "Go live on 2028-06-01.")
    assert not r["conflicts"]


@pytest.mark.parametrize("phrase", ["We don’t need a blog.", "We won’t use a blog.", "No blog."])
def test_typographic_negation_and_preserved_exclusions(phrase):
    r = review(phrase)
    assert not r["checklist"]
    assert check(r, "exclusions", "Out of scope: blog")["passed"]
    assert not check(r, "exclusions", "Add a blog")["passed"]


def test_mixed_changes_and_unapproved_grounded_value():
    r = review("We need Home and Contact. Owner is Mira.", "Maybe add a blog.")
    assert not any(t["field_id"] == "features" for t in r["checklist"])
    assert not check(r, "features", "Add a blog", approved=False)["passed"]
    result = check(r, "owner", "Mira", approved=False)
    assert result["passed"] and result["findings"][0]["code"] == "NEEDS_HUMAN_APPROVAL"


def test_duplicate_evidence_identifiers_rejected():
    r = review("Owner is Mira.")
    row = next(e for e in r["evidence"] if e["field_id"] == "owner")
    assert not check(r, "owner", "Mira", [row, row])["passed"]


def test_conditional_exclusion_is_not_a_decision():
    r = review("If possible, no checkout.")
    assert not any(e["status"] == "excluded" for e in r["evidence"])
    assert any(e["field_id"] == "exclusions" and e["status"] == "unclear" for e in r["evidence"])


def test_omitted_exclusion_is_still_checked():
    r = review("We need Home and Menu. No checkout.")
    e = [e for e in r["evidence"] if e["field_id"] == "pages"]
    assert any(f["code"] == "EXCLUDED_SCOPE" for f in check(r, "pages", "Add checkout", e)["findings"])


@pytest.mark.parametrize("amount", ["₹1.5 lakh", "INR 2,50,000", "$20k", "Rs. 75,000"])
def test_currency_scale_preserved(amount):
    r = review(f"Budget is {amount}.")
    assert check(r, "budget", amount)["passed"]
    assert not check(r, "budget", "₹1.5")["passed"]


def test_every_visible_checklist_line_can_be_rechecked():
    r = review(
        "Build Home and Contact. Budget is ₹65,000. Owner is Kiran.",
        "Build a contact form.",
        "Fields: name and email.",
        "Send submissions to the sales team.",
        "Launch on 12 March 2028.",
    )
    for task in r["checklist"]:
        assert task["status"] == "proposed"
        rows = [e for e in r["evidence"] if e["id"] in task["evidence_ids"]]
        assert check(r, task["field_id"], task["title"], rows)["passed"]


def test_budget_ceiling_does_not_authorise_a_fixed_price():
    r = review("Our budget cap is ₹90,000.")
    assert check(r, "budget", "cap ₹90,000")["passed"]
    assert not check(r, "budget", "₹90,000")["passed"]
