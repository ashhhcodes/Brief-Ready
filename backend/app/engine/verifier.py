"""Exact Unicode code-point span verifier and zero-ML deterministic POST /check guard."""

from __future__ import annotations

import re
import time
from typing import Dict, List, Set

from ..config import FIELD_LABELS
from ..schemas import (
    CheckFinding,
    CheckRequest,
    CheckResponse,
    EvidenceRecord,
    SpanCheck,
)
from .brief_builder import TASK_TEMPLATES
from .conflicts import detect_conflicts
from .decisions import active_records
from .intent import contextual_parent
from .extractor import extract_evidence

# Functional build actions that MUST be explicitly backed by confirmed evidence —
# e.g., mentioning a "Contact" page does NOT approve "Build a contact form".
SCOPE_ADDITION_PATTERNS: List[tuple[str, re.Pattern[str]]] = [
    ("contact form", re.compile(r"\bcontact\s+form\b", re.IGNORECASE)),
    (
        "booking system",
        re.compile(
            r"\b(?:booking\s+(?:portal|form|system|engine)|online\s+booking|appointment\s+scheduling)\b",
            re.IGNORECASE,
        ),
    ),
    (
        "checkout",
        re.compile(r"\b(?:online\s+checkout|checkout|shopping\s+cart|e-?commerce)\b", re.IGNORECASE),
    ),
    (
        "payment processing",
        re.compile(
            r"\b(?:payment\s+processing|payment\s+gateway|accept\s+payments?|stripe\s+checkout)\b",
            re.IGNORECASE,
        ),
    ),
    ("blog", re.compile(r"\b(?:blog|cms\s+articles?|news\s+feed)\b", re.IGNORECASE)),
    (
        "user accounts",
        re.compile(
            r"\b(?:user\s+accounts?|logins?|authentication|sign[- ]?up|member\s+portal)\b", re.IGNORECASE
        ),
    ),
    ("live chat", re.compile(r"\b(?:live\s+chat|chat\s+widget|chatbot)\b", re.IGNORECASE)),
    (
        "newsletter signup",
        re.compile(r"\b(?:newsletter(?:\s+signup|\s+popup|\s+form)?|mailing\s+list)\b", re.IGNORECASE),
    ),
    (
        "search feature",
        re.compile(
            r"\b(?:search\s+bar|search\s+feature|site\s+search|portfolio\s+filter)\b", re.IGNORECASE
        ),
    ),
    (
        "multilingual support",
        re.compile(r"\b(?:multilingual|multi[- ]language|translation\s+toggle)\b", re.IGNORECASE),
    ),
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
    if (
        record.span.start < 0
        or record.span.end > len(source_text)
        or record.span.end <= record.span.start
    ):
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


def _normal(text: str) -> str:
    return " ".join(text.split()).casefold().rstrip(".")


def _supported(field: str, text: str, rows: List[EvidenceRecord]) -> bool:
    """Allow known presentations of grounded values. Do not infer semantic equivalence."""
    values = list(dict.fromkeys(row.value for row in rows if row.value))
    if not values:
        return False
    text = _normal(text)
    value = "; ".join(values)
    if field == "exclusions":
        options = [f"Out of scope: {value}", f"Exclude {value}", f"Exclusions: {value}"]
        options.extend(r.quote for r in rows if r.quote and r.has_negation)
    else:
        label = FIELD_LABELS.get(field, field)
        options = [value, f"{label}: {value}", f"{field.replace('_', ' ')}: {value}"]
        if field in TASK_TEMPLATES:
            options.append(TASK_TEMPLATES[field].format(val=value))
        prefixes = {
            "launch_date": ("Go live on", "Launch on", "Launch:"),
            "owner": ("Owner is", "Approver:"),
            "budget": ("Budget is",),
            "features": ("Build", "Add", "Build a", "Add a", "Include"),
            "pages": ("Build", "Include", "Build pages:"),
        }
        options.extend(f"{lead} {value}" for lead in prefixes.get(field, ()))
        if field == "pages":
            options += [option.replace(", ", " and ") for option in options]
    return any(text == _normal(option) for option in options)


def _identity(r: EvidenceRecord) -> tuple:
    return (
        r.field_id,
        r.status,
        r.value,
        r.source_index,
        r.quote,
        r.span.start if r.span else None,
        r.span.end if r.span else None,
    )


def run_check(req: CheckRequest) -> CheckResponse:
    """Rebuild current facts from source text even when the caller sends a subset."""
    t0 = time.perf_counter()
    sources = req.get_sources()
    extracted, _ = extract_evidence([(idx, f"R{idx}", text) for idx, text in sources.items()])
    current = active_records(extracted)
    facts = {_identity(row): row for row in current}
    known = {_identity(row) for row in extracted}
    evidence_by_id: Dict[str, EvidenceRecord] = {}
    findings: List[CheckFinding] = []
    span_checks: List[SpanCheck] = []
    seen: Set[str] = set()

    for rec in req.evidence:
        sc = verify_single_span(rec, sources)
        span_checks.append(sc)
        key = _identity(rec)
        if not sc.valid or key not in known or rec.id in seen:
            findings.append(
                CheckFinding(
                    severity="block",
                    code="INVALID_SPAN" if not sc.valid else "UNGROUNDED_ITEM",
                    message=sc.reason
                    or "Evidence is duplicated or inconsistent with the source. Refresh review.",
                    field_id=rec.field_id,
                    evidence_id=rec.id,
                )
            )
        elif key in facts:
            evidence_by_id[rec.id] = facts[key]
        seen.add(rec.id)

    conflicts = [*detect_conflicts(current), *req.conflicts]
    blocked_fields = {c.field_id for c in conflicts if c.resolution_status == "open"}
    if any(c.kind == "scope_reversal" and c.resolution_status == "open" for c in conflicts):
        blocked_fields.add("features")
    exclusions = [r for r in current if r.status == "excluded"]
    if req.revision != req.latest_revision:
        findings.append(
            CheckFinding(
                severity="block",
                code="STALE_REVISION",
                message="Review revision differs from the latest revision.",
            )
        )

    # Prevent ambiguous UI reconciliation when two edits share an identifier.
    if len({item.id for item in req.items}) != len(req.items):
        findings.append(CheckFinding(
            severity="block", code="UNGROUNDED_ITEM",
            message="Duplicate item identifiers. Rebuild the edited checklist before approval.",
        ))

    for item in req.items:

        def report(code: str, message: str, eid=None, severity="block"):
            findings.append(
                CheckFinding(
                    item_id=item.id,
                    field_id=item.field_id,
                    evidence_id=eid,
                    severity=severity,
                    code=code,
                    message=message,
                )
            )

        if item.cited_revision != req.latest_revision:
            report("STALE_REVISION", "Refresh this item against the current revision.")
        if TO_BE_CONFIRMED_RE.fullmatch(item.text):
            continue
        if item.field_id in blocked_fields:
            report(
                "OPEN_CONFLICT", "Resolve the conflicting client replies before committing this item."
            )
        if item.field_id != "exclusions":
            for row in exclusions:
                terms = (term.strip() for term in re.split(r"[,;/]+", row.value or ""))
                if any(
                    len(t) >= 3 and re.search(rf"\b{re.escape(t)}\b", item.text, re.I) for t in terms
                ):
                    report("EXCLUDED_SCOPE", "This item includes explicitly excluded work.", row.id)
                    break
        if any(eid not in seen for eid in item.evidence_ids):
            report("INVALID_SPAN", "Unknown evidence reference.")
            continue
        rows = [evidence_by_id[eid] for eid in item.evidence_ids if eid in evidence_by_id]
        parents = {p.id for row in rows if (p := contextual_parent(row, current))}
        if not parents.issubset({r.id for r in rows}) or len(rows) != len(item.evidence_ids):
            report("UNGROUNDED_ITEM", "Cite both the original question and its reply.")
            continue
        rows = [row for row in rows if row.id not in parents]
        required = "excluded" if item.field_id == "exclusions" else "confirmed"
        if (
            not rows
            or any(row.field_id != item.field_id or row.status != required for row in rows)
        ):
            if any(r.status == "unclear" for r in rows) and not item.human_approved:
                report(
                    "UNCERTAIN_EVIDENCE",
                    "This decision still needs client confirmation.",
                    severity="warn",
                )
            report("UNGROUNDED_ITEM", "Cite current evidence for this field or use 'To be confirmed'.")
            continue
        if not _supported(item.field_id, item.text, rows):
            if item.field_id == "exclusions":
                report("EXCLUDED_SCOPE", "Preserve the exclusion wording or use the out-of-scope label.")
            else:
                label = next(
                    (
                        name
                        for name, pattern in SCOPE_ADDITION_PATTERNS
                        if pattern.search(item.text)
                        and not any(pattern.search(r.value or "") for r in rows)
                    ),
                    None,
                )
                reason = (
                    f"Unsupported addition: {label}."
                    if label
                    else "Edited value differs from the cited requirement."
                )
                code = (
                    "UNAPPROVED_SCOPE_ADDITION"
                    if label or item.field_id in ("pages", "features")
                    else "UNGROUNDED_ITEM"
                )
                report(
                    code,
                    reason + " Restore the draft wording or record a client reply.",
                    item.evidence_ids[0],
                )
            continue
        if not item.human_approved:
            report("NEEDS_HUMAN_APPROVAL", "Awaiting reviewer approval.", item.evidence_ids[0], "warn")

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
