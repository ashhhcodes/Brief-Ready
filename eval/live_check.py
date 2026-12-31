"""Smoke-test a local BriefReady server on port 8000 with synthetic inputs."""
import argparse
import json

import httpx


def check(api, full):
    health = api.get("/health").raise_for_status().json()
    assert health["rules_ready"]
    request = dict(request_id="local-smoke", revision=2, original_text="📌 Add search, not a blog.",
                   replies=["Budget is ₹45,000."])
    result = api.post("/review", json={**request, "mode": "full"}).raise_for_status().json()
    assert result["revision"] == 2 and result["request_id"] == request["request_id"]
    assert 0 < len(result["questions"]) <= 5
    rows = result["evidence"]
    for row in rows:
        if row["quote"]:
            text = [request["original_text"], *request["replies"]][row["source_index"]]
            assert text[row["span"]["start"]:row["span"]["end"]] == row["quote"]
    assert ("search", "confirmed") in [(r["value"], r["status"]) for r in rows]
    assert ("blog", "excluded") in [(r["value"], r["status"]) for r in rows]
    ids = [r["id"] for r in rows if r["field_id"] == "budget" and r["status"] == "confirmed"]
    assert ids
    for amount, expected in [("₹45,000", True), ("₹4,50,000", False)]:
        item = dict(id="estimate", field_id="budget", text=amount, evidence_ids=ids,
                    cited_revision=2, human_approved=True)
        payload = dict(**request, evidence=rows, conflicts=result["conflicts"],
                       latest_revision=2, items=[item])
        verdict = api.post("/check", json=payload).raise_for_status().json()
        assert verdict["passed"] is expected
    generated = sum(q["origin"] == "ollama" and bool(q["example_ids"]) for q in result["questions"])
    print(json.dumps(dict(mode=result["mode_effective"], generated=generated,
                          fallbacks=result["fallbacks"], budget_checks=2), indent=2))
    if full:
        assert health["ollama_reachable"] and result["fallbacks"]["ml_used"]
        assert generated and result["mode_effective"] == "full"
    else:
        assert not generated and result["mode_effective"] == "rules_only"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--full", action="store_true", help="Require local models instead of rules-only")
    with httpx.Client(base_url="http://127.0.0.1:8000", timeout=60, trust_env=False) as client:
        check(client, parser.parse_args().full)
