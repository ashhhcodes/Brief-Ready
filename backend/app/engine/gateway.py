"""Stateless release policy for callers that keep approval receipts in memory.

Receipts detect edit drift. They do not authenticate a person or the supplied
history. No message, receipt or release is logged or persisted here.
"""
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field
from typing import Literal

from ..schemas import CheckItem, CheckRequest
from .verifier import TO_BE_CONFIRMED_RE, run_check


@dataclass(frozen=True)
class Receipt:
    item_id: str
    revision: int
    digest: str = field(repr=False)


@dataclass(frozen=True)
class Decision:
    item_id: str
    state: Literal["BLOCK", "PENDING", "READY", "UNRESOLVED"]
    reasons: tuple[str, ...]


@dataclass(frozen=True)
class Preview:
    decisions: tuple[Decision, ...]
    checklist: tuple[str, ...] = field(repr=False)
    exclusions: tuple[str, ...] = field(repr=False)


def _digest(req: CheckRequest, item: CheckItem) -> str:
    # Use source identity, not sequential evidence IDs which can be renumbered.
    # A later revision may keep unchanged items only after a fresh rules check.
    evidence = {r.id: r for r in req.evidence}
    citations = []
    for eid in item.evidence_ids:
        rec = evidence[eid]
        citations.append((rec.field_id, rec.status, rec.source_index,
                          rec.span.start, rec.span.end, rec.quote, rec.value))
    payload = [req.request_id, item.id, item.field_id, item.text, citations]
    return hashlib.sha256(json.dumps(payload, ensure_ascii=True).encode()).hexdigest()


def _unique(items):
    ids = [item.id for item in items]
    if len(ids) != len(set(ids)):
        raise ValueError("Ambiguous item identifiers")


def record_approval(req: CheckRequest, item_id: str) -> Receipt:
    """Call only on an explicit reviewer action, never from the AI pipeline."""
    _unique(req.items)
    item = next((i for i in req.items if i.id == item_id), None)
    if not item or not item.human_approved or TO_BE_CONFIRMED_RE.fullmatch(item.text):
        raise ValueError("An explicit decision on a supported item is required")
    result = run_check(req.model_copy(update={"items": [item]}))
    if not result.passed or result.warning_count:
        raise ValueError("Resolve the findings before approving")
    return Receipt(item.id, req.revision, _digest(req, item))


def preview(req: CheckRequest, receipts: tuple[Receipt, ...] = ()) -> Preview:
    """Revalidate current evidence and bind output to the exact approved wording."""
    _unique(req.items)
    approved = {r.item_id: r for r in receipts}
    if len(approved) != len(receipts):
        raise ValueError("Ambiguous approval receipts")
    result = run_check(req)
    decisions, checklist, exclusions = [], [], []
    for item in req.items:
        reasons = tuple(dict.fromkeys(
            f.code for f in result.findings if f.severity == "block"
            and f.item_id in (None, item.id)
        ))
        receipt = approved.get(item.id)
        if reasons:
            decision = Decision(item.id, "BLOCK", reasons)
        elif TO_BE_CONFIRMED_RE.fullmatch(item.text):
            decision = Decision(item.id, "UNRESOLVED", ("OPEN_DECISION",))
        elif not item.human_approved or receipt is None:
            decision = Decision(item.id, "PENDING", ("APPROVAL_REQUIRED",))
        elif receipt.revision > req.revision or receipt.digest != _digest(req, item):
            decision = Decision(item.id, "PENDING", ("REAPPROVAL_REQUIRED",))
        else:
            decision = Decision(item.id, "READY", ("EVIDENCE_AND_APPROVAL_MATCH",))
            (exclusions if item.field_id == "exclusions" else checklist).append(item.text)
        decisions.append(decision)
    return Preview(tuple(decisions), tuple(checklist), tuple(exclusions))
