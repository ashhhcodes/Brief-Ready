"""Offline demonstration of approval drift and conflict recovery on synthetic inputs."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from backend.app.engine.gateway import preview, record_approval
from backend.app.engine.pipeline import run_review
from backend.app.schemas import CheckItem, CheckRequest, ReviewRequest


def snapshot(revision, replies=(), approved=False):
    request = ReviewRequest(request_id="synthetic-demo", revision=revision,
                            original_text="Build Home and Contact. Budget is ₹45,000.",
                            replies=list(replies))
    review = run_review(request)
    items = [
        CheckItem(id=t.id, field_id=t.field_id, text=t.title, evidence_ids=t.evidence_ids,
                  cited_revision=revision, human_approved=approved)
        for t in review.checklist
    ]
    return CheckRequest(**request.model_dump(exclude={"mode"}), latest_revision=revision,
                        items=items, evidence=review.evidence, conflicts=review.conflicts)


def replay():
    initial = snapshot(1)
    yield "Before approval", preview(initial)
    # Simulated clicks on this fixture only. The production reviewer supplies approval.
    approved = snapshot(1, approved=True)
    approvals = tuple(record_approval(approved, i.id) for i in approved.items)
    yield "Explicit approval", preview(approved, approvals)
    edited = snapshot(2, approved=True)
    budget = next(i for i in edited.items if i.field_id == "budget")
    budget.text = "Budget: ₹4,50,000"
    yield "Unsupported amount", preview(edited, approvals)
    budget.text = "Budget: ₹45,000"
    yield "Supported rewording", preview(edited, approvals)
    changed = snapshot(3, ["Budget is ₹52,000."], approved=True)
    yield "Conflicting reply", preview(changed, approvals)
    restored = snapshot(4, approved=True)
    yield "Restore approved text", preview(restored, approvals)


if __name__ == "__main__":
    for title, result in replay():
        print(title)
        for row in result.decisions:
            print(f"  {row.item_id:14} {row.state:12} {', '.join(row.reasons)}")
        print(f"  Eligible checklist items: {len(result.checklist)}")
