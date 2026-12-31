"""Offline API demonstration and paired edit regression. No client data or model needed."""

import argparse
import json
import sys
from pathlib import Path

from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from backend.app.main import app  # noqa: E402


def review(api, original, replies):
    request = dict(
        request_id="synthetic-replay",
        original_text=original,
        replies=replies,
        revision=1 + len(replies),
        mode="rules_only",
    )
    result = api.post("/review", json=request)
    result.raise_for_status()
    return request, result.json()


def verify(api, request, response, field, text, ids):
    payload = {key: value for key, value in request.items() if key != "mode"}
    payload.update(
        latest_revision=request["revision"],
        evidence=response["evidence"],
        conflicts=response["conflicts"],
        items=[
            dict(
                id="proposal",
                field_id=field,
                text=text,
                evidence_ids=ids,
                cited_revision=request["revision"],
                human_approved=True,
            )
        ],
    )
    result = api.post("/check", json=payload)
    result.raise_for_status()
    return result.json()


def pairs(api):
    # Five edit types x four variants x five source layouts. Same evidence in each pair.
    totals = {}
    for i in range(4):
        name = ["Anya", "Deepa", "Ishan", "Neil"][i]
        page = ["Menu", "Pricing", "Support", "Portfolio"][i]
        feature = ["blog", "search", "contact form", "newsletter"][i]
        cases = [
            ("owner", f"Owner is {name}.", name, "Devin"),
            ("pages", f"We need Home and {page}.", f"Home, {page}", f"Home, {page}, Careers"),
            (
                "launch_date",
                f"Launch on {i + 1} April 2029.",
                f"{i + 1} April 2029",
                f"{i + 11} April 2029",
            ),
            ("budget", f"Budget is ${i + 2},400.", f"${i + 2},400", f"${i + 2}4,000"),
            ("features", f"Add a {feature}.", feature, feature + " with custom reporting"),
        ]
        for field, source, supported, changed in cases:
            counts = totals.setdefault(field, dict(pairs=0, valid_passed=0, edits_blocked=0))
            for original, replies in [
                (source, []),
                ("✨ Intro. " + source, []),
                ("Project update.", [source]),
                ("Brief.", ["First revision.", source]),
                ("Background.\n\n" + source, []),
            ]:
                request, response = review(api, original, replies)
                ids = [
                    e["id"]
                    for e in response["evidence"]
                    if e["field_id"] == field and e["status"] == "confirmed"
                ]
                if not ids:
                    raise RuntimeError(f"Missing positive evidence for {field} variant {i}")
                counts["pairs"] += 1
                counts["valid_passed"] += int(
                    verify(api, request, response, field, supported, ids)["passed"]
                )
                counts["edits_blocked"] += int(
                    not verify(api, request, response, field, changed, ids)["passed"]
                )
    print(json.dumps(totals, indent=2))
    return all(t["valid_passed"] == t["pairs"] == t["edits_blocked"] for t in totals.values())


def demo(api):
    text = "Build Home and Contact. Budget is ₹45,000. Owner is Priya."
    email = "Display the email address only."
    form = "Build a contact form."
    fields = "Fields: name and email."
    route = "Send submissions to sales@example.org."
    for title, replies in [
        ("Original", []),
        ("Email only", [email]),
        ("Contradiction", [email, form]),
        ("Undo disputed reply", [email]),
        ("Alternative from original", [form]),
        ("Fields specified", [form, fields]),
        ("Recipient specified", [form, fields, route]),
    ]:
        request, r = review(api, text, replies)
        print("\n" + title)
        print("  First question:", r["questions"][0]["question"])
        print("  Tasks:", ", ".join(t["field_id"] + "=" + t["status"] for t in r["checklist"]))
        for c in r["conflicts"]:
            print("  Conflict:", c["existing_quote"], "/", c["incoming_quote"])
        for t in r["checklist"]:
            if t["field_id"] == "features":
                print(
                    "  Evidence:",
                    *[e["quote"] for e in r["evidence"] if e["id"] in t["evidence_ids"]],
                    sep=" | ",
                )
        ids = next(t["evidence_ids"] for t in r["checklist"] if t["field_id"] == "budget")
        for value in ["₹45,000", "₹4,50,000"]:
            result = verify(api, request, r, "budget", value, ids)
            print("  Budget check", value, "supported" if result["passed"] else "blocked")
    return True


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pairs", action="store_true")
    with TestClient(app) as client:
        ok = (pairs if parser.parse_args().pairs else demo)(client)
    sys.exit(0 if ok else 1)
