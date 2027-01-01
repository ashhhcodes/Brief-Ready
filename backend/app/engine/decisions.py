"""Compute the active view from original sources. Never mutate the evidence history."""

import re
from datetime import datetime

from ..schemas import EvidenceRecord

_FINAL_LAUNCH = re.compile(
    r"^(?:the\s+)?final\s+(?:(?:launch|go[- ]live)(?:\s+date)?|date)\s*(?:is|:|on)\s*", re.I
)


def active_records(evidence: list[EvidenceRecord]) -> list[EvidenceRecord]:
    """Only an explicit, unconditional, single-date final reply supersedes a date."""
    cutoff = 0
    for row in evidence:
        if (
            row.field_id == "launch_date"
            and row.status == "confirmed"
            and row.source_index
            and row.quote
            and row.value
        ):
            match = _FINAL_LAUNCH.match(row.quote)
            if match and row.quote[match.end() :].strip() == row.value:
                cutoff = max(cutoff, row.source_index)
    return [r for r in evidence if r.field_id != "launch_date" or (r.source_index or 0) >= cutoff]


def calendar_date(value: str) -> str | None:
    value = re.sub(r"(?<=\d)(?:st|nd|rd|th)\b", "", value, flags=re.I).replace(",", "")
    value = re.sub(r"\bSept\b", "Sep", value, flags=re.I)
    for fmt in ("%Y-%m-%d", "%d %B %Y", "%d %b %Y", "%B %d %Y", "%b %d %Y"):
        try:
            return datetime.strptime(value, fmt).date().isoformat()
        except ValueError:
            continue
    return None


FORM_FIELDS = re.compile(r"^(?:contact )?(?:form )?fields?\s*:\s*[a-z][a-z ,&-]*$", re.I)
FORM_RECIPIENT = re.compile(
    r"^(?:send|route|forward) (?:form )?(?:submissions|enquiries|inquiries) to "
    r"(?:(?:the )?[a-z]+ team|[\w.+-]+@[\w.-]+\.[a-z]{2,})$",
    re.I,
)
CONTACT_METHOD = "How should visitors contact you — email link, form, phone, or another method?"
FORM_DETAILS = "Which fields should the contact form collect, and who should receive submissions?"
FORM_FIELDS_ONLY = "Which fields should the contact form collect?"
FORM_RECIPIENT_ONLY = "Who should receive contact form submissions?"
NO_FORM = "How should visitors contact you without a form — email, phone, or another method?"
CONTACT_QUESTIONS = {CONTACT_METHOD, FORM_DETAILS, FORM_FIELDS_ONLY, FORM_RECIPIENT_ONLY, NO_FORM}
EMAIL_ONLY = re.compile(
    r"\b(?:display|show|list)\s+(?:the\s+)?email address only\b|\bemail[- ]only\b", re.I
)


def contact_question(records: list[EvidenceRecord]) -> str | None:
    """Page labels are not authorisation for interactive features."""
    confirmed = [r for r in records if r.status == "confirmed"]
    features = " ".join(r.value or "" for r in confirmed if r.field_id == "features")
    if re.search(r"\bcontact form\b", features, re.I):
        details = [r.value or "" for r in confirmed if r.field_id == "features"]
        fields = any(FORM_FIELDS.fullmatch(v) for v in details)
        recipient = any(FORM_RECIPIENT.fullmatch(v) for v in details)
        if fields and recipient:
            return None
        if fields:
            return FORM_RECIPIENT_ONLY
        if recipient:
            return FORM_FIELDS_ONLY
        return FORM_DETAILS
    if EMAIL_ONLY.search(features):
        return None
    if any(r.field_id == "pages" and re.search(r"\bcontact\b", r.value or "", re.I) for r in confirmed):
        if any(r.status == "excluded" and re.search(r"\bform\b", r.quote or "", re.I) for r in records):
            return NO_FORM
        return CONTACT_METHOD
    return None
