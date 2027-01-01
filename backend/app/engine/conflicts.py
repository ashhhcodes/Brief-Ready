"""Conflict & tentative-change detection with revision dependency tracking."""

from __future__ import annotations

import re
from typing import Dict, List, Set

from ..schemas import ConflictRecord, EvidenceRecord
from .decisions import EMAIL_ONLY, calendar_date
from .extractor import is_tentative_change

SINGLE_VALUE_FIELDS = ("launch_date", "owner", "budget")


def _normalize_value(value: str | None) -> str:
    if not value:
        return ""
    return re.sub(r"\s+", " ", value.strip().lower()).rstrip(".")


def _extract_feature_tokens(value: str | None) -> Set[str]:
    if not value:
        return set()
    aliases = {
        "online checkout": "checkout", "user account": "user accounts",
        "login": "logins", "live chat widget": "live chat", "payment": "payments",
    }
    tokens = {_normalize_value(t) for t in re.split(r"[,;/]+", value) if t.strip()}
    return {aliases.get(tok, tok) for tok in tokens}


def detect_conflicts(evidence: List[EvidenceRecord]) -> List[ConflictRecord]:
    """Detect tentative changes, direct contradictions, and scope reversals.

    Hard invariant: a tentative reply (e.g., R3 'Maybe 17 May instead.') MUST NOT
    overwrite an earlier confirmed value (e.g., R2 'Go live on 12 May 2027.').
    Both quotes are preserved side by side inside ConflictRecord.
    """
    conflicts: List[ConflictRecord] = []
    counter = 0

    def next_id() -> str:
        nonlocal counter
        counter += 1
        return f"cf-{counter:03d}"

    # 1. Single-value fields (launch_date, owner, budget)
    by_field: Dict[str, List[EvidenceRecord]] = {}
    for rec in evidence:
        if rec.status == "missing" or rec.span is None or rec.quote is None or rec.source_index is None:
            continue
        by_field.setdefault(rec.field_id, []).append(rec)

    for field_id in SINGLE_VALUE_FIELDS:
        recs = by_field.get(field_id, [])
        if len(recs) < 2:
            continue
        # Anchor on the earliest confirmed record (or earliest record if none confirmed)
        confirmed = [r for r in recs if r.status == "confirmed"]
        if not confirmed:
            continue
        anchor = confirmed[0]
        anchor_val = _normalize_value(anchor.value)

        for incoming in recs:
            if incoming.id == anchor.id:
                continue
            incoming_val = _normalize_value(incoming.value)
            if (field_id == "launch_date" and calendar_date(anchor_val)
                    and calendar_date(anchor_val) == calendar_date(incoming_val)):
                continue
            reopened = field_id == "budget" and incoming.status == "unclear"
            if not incoming_val or (incoming_val == anchor_val and not reopened):
                continue
            # Ensure chronological / later comparison
            if (incoming.source_index or 0) < (anchor.source_index or 0):
                continue

            tentative = is_tentative_change(incoming)
            kind = "tentative_change" if tentative else "direct_contradiction"
            src_a = anchor.source_label or f"source {anchor.source_index}"
            src_b = incoming.source_label or f"source {incoming.source_index}"

            if kind == "tentative_change":
                summary = (
                    f"Tentative reply in {src_b} suggests changing confirmed {field_id} "
                    f"from {src_a} without approval. Keeping both quotes side by side and "
                    f"suspending dependent tasks."
                )
            else:
                summary = (
                    f"Conflicting {field_id} values between {src_a} and {src_b}. "
                    f"Human reviewer must confirm which value stays."
                )

            assert anchor.quote is not None and anchor.span is not None and anchor.source_index is not None
            assert incoming.quote is not None and incoming.span is not None and incoming.source_index is not None

            conflicts.append(
                ConflictRecord(
                    id=next_id(),
                    field_id=field_id,
                    kind=kind,  # type: ignore[arg-type]
                    summary=summary,
                    existing_evidence_id=anchor.id,
                    incoming_evidence_id=incoming.id,
                    existing_quote=anchor.quote,
                    existing_span=anchor.span,
                    existing_source_index=anchor.source_index,
                    incoming_quote=incoming.quote,
                    incoming_span=incoming.span,
                    incoming_source_index=incoming.source_index,
                    resolution_status="open",
                    requires_human_approval=True,
                )
            )

    # 2. Scope reversals (excluded item later added as feature, or confirmed feature later excluded)
    exclusions = [r for r in by_field.get("exclusions", []) if r.status == "excluded"]
    features = by_field.get("features", [])
    for excl in exclusions:
        excl_tokens = _extract_feature_tokens(excl.value)
        if not excl_tokens:
            continue
        for feat in features:
            feat_tokens = _extract_feature_tokens(feat.value)
            overlap = excl_tokens & feat_tokens
            if not overlap:
                continue
            if excl.quote is None or excl.span is None or excl.source_index is None:
                continue
            if feat.quote is None or feat.span is None or feat.source_index is None:
                continue
            # Preserve chronological ordering
            earlier, later = (excl, feat) if excl.source_index <= feat.source_index else (feat, excl)
            item_name = ", ".join(sorted(overlap))
            src_a = earlier.source_label or f"source {earlier.source_index}"
            src_b = later.source_label or f"source {later.source_index}"
            conflicts.append(
                ConflictRecord(
                    id=next_id(),
                    field_id="exclusions",
                    kind="scope_reversal",
                    summary=(
                        f"Scope reversal on '{item_name}': {src_a} and {src_b} disagree "
                        f"on whether it is excluded or included."
                    ),
                    existing_evidence_id=earlier.id,
                    incoming_evidence_id=later.id,
                    existing_quote=earlier.quote,  # type: ignore[arg-type]
                    existing_span=earlier.span,  # type: ignore[arg-type]
                    existing_source_index=earlier.source_index,  # type: ignore[arg-type]
                    incoming_quote=later.quote,  # type: ignore[arg-type]
                    incoming_span=later.span,  # type: ignore[arg-type]
                    incoming_source_index=later.source_index,  # type: ignore[arg-type]
                    resolution_status="open",
                    requires_human_approval=True,
                )
            )

    for later in features:
        if later.status != "unclear" or later.source_index is None:
            continue
        pending = _extract_feature_tokens(later.value)
        for prior in features:
            if prior.status != "confirmed" or prior.source_index is None or prior.source_index >= later.source_index:
                continue
            if pending & _extract_feature_tokens(prior.value):
                conflicts.append(ConflictRecord(
                    id=next_id(), field_id="features", kind="tentative_change",
                    summary="A later reply puts a confirmed feature in doubt. Confirm the launch scope.",
                    existing_evidence_id=prior.id, incoming_evidence_id=later.id,
                    existing_quote=prior.quote, incoming_quote=later.quote,
                    existing_span=prior.span, incoming_span=later.span,
                    existing_source_index=prior.source_index, incoming_source_index=later.source_index,
                ))
                break

    # Email-only and a contact form are mutually exclusive even without "no".
    email = next((r for r in features if r.status == "confirmed" and EMAIL_ONLY.search(r.value or "")), None)
    form = next((r for r in features if "contact form" in (r.value or "").lower()), None)
    if email and form:
        a, b = sorted((email, form), key=lambda r: r.source_index)
        conflicts.append(ConflictRecord(
            id=next_id(), field_id="features", kind="scope_reversal",
            summary="Email only and a contact form disagree. Confirm the contact method.",
            existing_evidence_id=a.id, incoming_evidence_id=b.id,
            existing_quote=a.quote, incoming_quote=b.quote,
            existing_span=a.span, incoming_span=b.span,
            existing_source_index=a.source_index, incoming_source_index=b.source_index,
        ))
    return conflicts
