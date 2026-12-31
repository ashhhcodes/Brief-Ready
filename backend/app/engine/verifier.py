"""Exact Unicode code-point span verifier and zero-ML deterministic POST /check guard."""

from __future__ import annotations

import re
import time
from typing import Dict, List, Set

from ..schemas import CheckFinding, CheckRequest, CheckResponse, EvidenceRecord, SpanCheck

# Functional build actions that MUST be explicitly backed by confirmed evidence —
# e.g., mentioning a "Contact" page does NOT approve "Build a contact form".
SCOPE_ADDITION_PATTERNS: List[tuple[str, re.Pattern[str]]] = [
    ("contact form", re.compile(r"\bcontact\s+form\b", re.IGNORECASE)),
    ("booking system", re.compile(r"\b(?:booking\s+(?:portal|form|system|engine)|online\s+booking|appointment\s+scheduling)\b", re.IGNORECASE)),
    ("checkout", re.compile(r"\b(?:online\s+checkout|checkout|shopping\s+cart|e-?commerce)\b", re.IGNORECASE)),
    ("payment processing", re.compile(r"\b(?:payment\s+processing|payment\s+gateway|accept\s+payments?|stripe\s+checkout)\b", re.IGNORECASE)),
    ("blog", re.compile(r"\b(?:blog|cms\s+articles?|news\s+feed)\b", re.IGNORECASE)),
    ("user accounts", re.compile(r"\b(?:user\s+accounts?|logins?|authentication|sign[- ]?up|member\s+portal)\b", re.IGNORECASE)),
    ("live chat", re.compile(r"\b(?:live\s+chat|chat\s+widget|chatbot)\b", re.IGNORECASE)),
    ("newsletter signup", re.compile(r"\b(?:newsletter(?:\s+signup|\s+popup|\s+form)?|mailing\s+list)\b", re.IGNORECASE)),
    ("search feature", re.compile(r"\b(?:search\s+bar|search\s+feature|site\s+search|portfolio\s+filter)\b", re.IGNORECASE)),
    ("multilingual support", re.compile(r"\b(?:multilingual|multi[- ]language|translation\s+toggle)\b", re.IGNORECASE)),
    ("public comments", re.compile(r"\b(?:public\s+comments?|comment\s+section)\b", re.IGNORECASE)),
]

TO_BE_CONFIRMED_RE = re.compile(r"^\s*to\s+be\s+confirmed\.?\s*$", re.IGNORECASE)


def verify_single_span(record: EvidenceRecord, sources: Dict[int, str]) -> SpanCheck:
    """Validate that a single EvidenceRecord obeys the exact substring & null contract."""
    if record.status == "missing":
        if record.quote is not None or record.span is not None or record.source_index is not None:
            return SpanCheck(
                evidence_id=record.id,
                valid=False,
                reason="missing evidence record must have quote=null, span=null, source_index=null",
            )
        return SpanCheck(evidence_id=record.id, valid=True, reason=None)

    if record.source_index is None or record.source_index not in sources:
        return SpanCheck(
            evidence_id=record.id,
            valid=False,
            reason=f"source_index {record.source_index} not found in request sources",
        )
    if record.span is None or record.quote is None:
        return SpanCheck(
            evidence_id=record.id,
            valid=False,
            reason=f"{record.status} record is missing quote or span",
        )

    source_text = sources[record.source_index]
    if record.span.start < 0 or record.span.end > len(source_text) or record.span.end <= record.span.start:
        return SpanCheck(
            evidence_id=record.id,
            valid=False,
            reason=f"span [{record.span.start}, {record.span.end}) out of bounds for source length {len(source_text)}",
        )

    actual = source_text[record.span.start : record.span.end]
    if actual != record.quote:
        return SpanCheck(
            evidence_id=record.id,
            valid=False,
            reason=f"substring mismatch at [{record.span.start}, {record.span.end})",
        )

    return SpanCheck(evidence_id=record.id, valid=True, reason=None)


def run_check(req: CheckRequest) -> CheckResponse:
    """Deterministic zero-ML, zero-LLM edit & scope guard."""
    t0 = time.perf_counter()
    sources = req.get_sources()
    evidence_by_id: Dict[str, EvidenceRecord] = {e.id: e for e in req.evidence}
    findings: List[CheckFinding] = []
    span_checks: List[SpanCheck] = []

    invalid_evidence_ids: Set[str] = set()
    for rec in req.evidence:
        sc = verify_single_span(rec, sources)
        span_checks.append(sc)
        if not sc.valid:
            invalid_evidence_ids.add(rec.id)
            findings.append(
                CheckFinding(
                    item_id=None,
                    severity="block",
                    code="INVALID_SPAN",
                    message=sc.reason or "Invalid span or missing invariant violation.",
                    field_id=rec.field_id,
                    evidence_id=rec.id,
                )
            )

    open_conflict_fields = {
        c.field_id for c in req.conflicts if c.resolution_status == "open"
    }

    # Build normalized set of excluded terms across all valid excluded records
    excluded_records = [
        e for e in req.evidence if e.status == "excluded" and e.id not in invalid_evidence_ids
    ]

    # Request-level stale revision guard
    if req.revision < req.latest_revision:
        findings.append(
            CheckFinding(
                item_id=None,
                severity="block",
                code="STALE_REVISION",
                message=(
                    f"Request revision ({req.revision}) is older than latest_revision "
                    f"({req.latest_revision}). Discard or re-run review."
                ),
            )
        )

    for item in req.items:
        # 1. Stale item revision
        if item.cited_revision < req.latest_revision:
            findings.append(
                CheckFinding(
                    item_id=item.id,
                    severity="block",
                    code="STALE_REVISION",
                    message=(
                        f"Item '{item.id}' cites revision {item.cited_revision}, "
                        f"older than latest revision {req.latest_revision}."
                    ),
                    field_id=item.field_id,
                )
            )

        # Allow explicit unresolved placeholder
        if TO_BE_CONFIRMED_RE.match(item.text):
            continue

        # 2. Resolve cited evidence
        cited_records = [
            evidence_by_id[eid] for eid in item.evidence_ids if eid in evidence_by_id
        ]
        unknown_eids = [eid for eid in item.evidence_ids if eid not in evidence_by_id]
        if unknown_eids:
            findings.append(
                CheckFinding(
                    item_id=item.id,
                    severity="block",
                    code="INVALID_SPAN",
                    message=f"Item cites unknown evidence_ids: {', '.join(unknown_eids)}.",
                    field_id=item.field_id,
                )
            )

        valid_confirmed = [
            r for r in cited_records if r.status == "confirmed" and r.id not in invalid_evidence_ids
        ]
        valid_excluded = [
            r for r in cited_records if r.status == "excluded" and r.id not in invalid_evidence_ids
        ]
        valid_unclear = [
            r for r in cited_records if r.status == "unclear" and r.id not in invalid_evidence_ids
        ]

        # 3. Open conflict blocks committing/approving the conflicted field
        if item.field_id in open_conflict_fields:
            findings.append(
                CheckFinding(
                    item_id=item.id,
                    severity="block",
                    code="OPEN_CONFLICT",
                    message=(
                        f"Field '{item.field_id}' has an unresolved conflict. "
                        f"Keep both quotes visible and resolve before committing."
                    ),
                    field_id=item.field_id,
                )
            )

        # 4. Excluded scope guard (prevent turning an exclusion into a deliverable)
        if item.field_id != "exclusions":
            for excl in excluded_records:
                excl_terms = [
                    t.strip().lower()
                    for t in re.split(r"[,;/]+", excl.value or "")
                    if len(t.strip()) >= 3
                ]
                item_lower = item.text.lower()
                hit = next((t for t in excl_terms if re.search(rf"\b{re.escape(t)}\b", item_lower)), None)
                if hit:
                    findings.append(
                        CheckFinding(
                            item_id=item.id,
                            severity="block",
                            code="EXCLUDED_SCOPE",
                            message=(
                                f"Item references '{hit}', which is explicitly excluded "
                                f"by evidence {excl.id} ('{excl.quote}')."
                            ),
                            field_id=item.field_id,
                            evidence_id=excl.id,
                        )
                    )

        # 5. Grounding requirement
        if not valid_confirmed and not valid_excluded:
            if valid_unclear:
                findings.append(
                    CheckFinding(
                        item_id=item.id,
                        severity="warn",
                        code="UNCERTAIN_EVIDENCE",
                        message=(
                            f"Item relies only on unclear/conditional evidence ({valid_unclear[0].id}). "
                            f"Mark as 'To be confirmed' until client confirms."
                        ),
                        field_id=item.field_id,
                        evidence_id=valid_unclear[0].id,
                    )
                )
            else:
                findings.append(
                    CheckFinding(
                        item_id=item.id,
                        severity="block",
                        code="UNGROUNDED_ITEM",
                        message=(
                            "Item has no valid confirmed or excluded evidence backing it. "
                            "Cite exact evidence or use 'To be confirmed'."
                        ),
                        field_id=item.field_id,
                    )
                )
            continue

        # 6. Scope-addition guard: block invented functional actions like "Build a contact form"
        #    when cited evidence only names a page ("Contact").
        evidence_blob = " ".join((r.quote or "") + " " + (r.value or "") for r in valid_confirmed)
        for label, pattern in SCOPE_ADDITION_PATTERNS:
            if pattern.search(item.text) and not pattern.search(evidence_blob):
                ref_ev = valid_confirmed[0]
                findings.append(
                    CheckFinding(
                        item_id=item.id,
                        severity="block",
                        code="UNAPPROVED_SCOPE_ADDITION",
                        message=(
                            f"Item introduces unapproved feature/action ('{label}') not backed by "
                            f"cited confirmed evidence ('{ref_ev.quote}')."
                        ),
                        field_id=item.field_id,
                        evidence_id=ref_ev.id,
                    )
                )

        # 7. Human approval reminder (warn only)
        if not item.human_approved:
            findings.append(
                CheckFinding(
                    item_id=item.id,
                    severity="warn",
                    code="NEEDS_HUMAN_APPROVAL",
                    message="Evidence check passed, awaiting explicit human reviewer approval.",
                    field_id=item.field_id,
                    evidence_id=(valid_confirmed[0].id if valid_confirmed else valid_excluded[0].id),
                )
            )

    blocked_count = sum(1 for f in findings if f.severity == "block")
    warning_count = sum(1 for f in findings if f.severity == "warn")
    latency_ms = round((time.perf_counter() - t0) * 1000, 3)

    return CheckResponse(
        request_id=req.request_id,
        revision=req.revision,
        latest_revision=req.latest_revision,
        passed=(blocked_count == 0),
        blocked_count=blocked_count,
        warning_count=warning_count,
        findings=findings,
        span_checks=span_checks,
        latency_ms=latency_ms,
    )
