"""Deterministic Layer A evidence extractor with exact Unicode code-point offsets.

Hard invariants:
- Never mutate source text before computing spans (source[start:end] == quote).
- Keep negation ('no', 'not', 'without', 'don't', 'never', 'skip', 'avoid', 'exclude')
  attached to its action/object.
- Keep condition/uncertainty ('if', 'might', 'maybe', 'possibly', 'perhaps', 'could',
  'depending on', 'unless', 'subject to', 'tentative', '?') attached to its verb.
- Never invent commitments or turn a page name (e.g. 'Contact') into a functional
  build task (e.g. 'Build a contact form').
- Emit missing records with quote=None, span=None, source_index=None.
"""

from __future__ import annotations

import re
from typing import List, Optional, Tuple

from ..config import CANONICAL_FIELDS
from ..schemas import EvidenceRecord, QualifierType, Span
from . import intent
from .clause_splitter import Clause, split_clauses
from .decisions import EMAIL_ONLY, FORM_FIELDS, FORM_RECIPIENT, calendar_date

# Negation / exclusion cues
NEGATION_RE = re.compile(
    r"\b(?:no|not|without|don['’]?t|do\s+not|won['’]?t|will\s+not|never|exclude|excluded|skip|avoid|drop|omit)\b",
    re.IGNORECASE,
)

# Condition / uncertainty cues
CONDITION_RE = re.compile(
    r"\b(?:if|unless|depending\s+on|depends\s+on|subject\s+to|assuming|provided\s+that|once\s+\w+\s+approves)\b",
    re.IGNORECASE,
)
UNCERTAINTY_RE = re.compile(
    r"\b(?:maybe|might|possibly|perhaps|could|tentative|tentatively|potentially|optional|unconfirmed|around|roughly|tbd|not\s+sure|unclear|possibly)\b",
    re.IGNORECASE,
)
TENTATIVE_CHANGE_RE = re.compile(
    r"\b(?:maybe|might|perhaps|possibly|could|tentative|instead|actually)\b|\?",
    re.IGNORECASE,
)

# Inline exclusion phrase inside an otherwise positive clause (e.g. "Home, Menu, and Hours pages without user accounts or newsletter popups")
INLINE_EXCLUSION_RE = re.compile(
    r"\b(?:without|except|excluding|no)\s+([^.;!?]+)",
    re.IGNORECASE,
)

# Pages extraction
PAGES_LABEL_RE = re.compile(r"\bpages?\s*:\s*([^.;!?]+)", re.IGNORECASE)
PAGES_LIST_RE = re.compile(
    r"\b(?i:with|need|include|just|want|build|create)\s+((?:[A-Z][a-zA-Z]+(?:\s*,\s*(?:and\s+)?|\s+and\s+))+[A-Z][a-zA-Z]+)(?:\s+pages?)?\b"
)
# Also capture leading capitalized list before "pages"
PAGES_BEFORE_WORD_RE = re.compile(
    r"\b((?:[A-Z][a-zA-Z]+(?:\s*,\s*(?:and\s+)?|\s+and\s+))+[A-Z][a-zA-Z]+)\s+pages?\b"
)

KNOWN_PAGE_NAMES = {
    "home", "about", "menu", "contact", "services", "pricing", "gallery",
    "team", "careers", "faq", "hours", "classes", "portfolio", "work",
    "projects", "locations", "privacy", "terms", "support", "stories",
}

# Dates extraction
MONTH_NAMES = (
    r"(?:jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|jun(?:e)?|"
    r"jul(?:y)?|aug(?:ust)?|sep(?:t(?:ember)?)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)"
)
FULL_DATE_RE = re.compile(
    rf"\b(\d{{1,2}}(?:st|nd|rd|th)?\s+{MONTH_NAMES}(?:\s+\d{{4}})?|{MONTH_NAMES}\s+\d{{1,2}}(?:st|nd|rd|th)?(?:,?\s+\d{{4}})?|\d{{4}}-\d{{2}}-\d{{2}})\b",
    re.IGNORECASE,
)
VAGUE_TIMELINE_RE = re.compile(
    r"\b(?:asap|as\s+soon\s+as\s+\w+|soon(?:ish)?|whenever|no\s+rush|"
    r"urgent(?:ly)?|quickly|(?:deadline|launch|date)\s*(?:is|:)?\s*tbd)\b",
    re.IGNORECASE,
)

# Owner extraction (case-insensitive keywords, capitalized proper-name capture)
OWNER_RE = re.compile(
    r"\b(?:(?i:(?:project\s+)?(?:owner|approver|decision[- ]maker)(?:\s+for\s+\w+)?"
    r"(?:\s+is\s+|\s*:\s*)(?:actually\s+)?)([A-Z][a-z]+)|"
    r"([A-Z][a-z]+)\s+(?i:(?:will\s+)?(?:signs?\s+off|is\s+(?:the\s+)?(?:owner|approver)|"
    r"owns?\s+approvals?|approves?\s+(?:the\s+)?(?:site|launch|design))))\b"
)

# Authority must be explicit and attached to a site decision.
_AUTHORITY = re.compile(
    r"^([A-Z][a-z]+(?: [A-Z][a-z]+)?)\s+"
    r"(?i:(?:will\s+)?(?:calls? the (?:final )?shots|has the final say|makes? the final (?:call|decision))"
    r" (?:on|about|over|for) (?:the |our )?(?:what (?:we|they|you) (?:publish|post|release)|site|website|design|launch|content|homepage|publication))$"
)
# A role as grammatical subject plus an explicit readership/use predicate.
# Preserve qualifiers rather than widening e.g. "local students" to all students.
_READERSHIP = re.compile(
    r"^(?:(?:mainly|mostly|primarily) )?"
    r"(?P<group>(?:(?:retired|local|young|adult|prospective|existing|new|small|international|graduate) ){0,3}"
    r"(?:homeowners|residents|students|patients|members|readers|visitors|parents|clients|customers|businesses|teachers)"
    r"(?: (?:in|from) (?-i:[A-Z][a-z]+(?: [A-Z][a-z]+){0,2}))?)"
    r" (?:will|should|may|might|could|would) (?:read|visit|use|browse) (?:it|(?:the|our) (?:website|site|page|blog))$",
    re.I,
)

# Budget extraction
_AMOUNT = r"\d+(?:,\d+)*(?:\.\d+)?"
_SCALE = r"(?:k|lakhs?|lacs?|crores?|million|thousand)"
BUDGET_RE = re.compile(
    rf"(?:[$£€₹]|\b(?:INR|USD|GBP|EUR|Rs\.?))\s*{_AMOUNT}(?:\s*{_SCALE})?\b"
    rf"|\b{_AMOUNT}\s*(?:usd|eur|gbp|inr|dollars?|pounds?|euros?|rupees?|{_SCALE})\b",
    re.IGNORECASE,
)
BUDGET_CONTEXT_RE = re.compile(
    r"\b(?:budget|spend|ceiling|cost|under|cap|limit|price)\b",
    re.IGNORECASE,
)

# Features & scope keywords (NOT bare page name "Contact")
FEATURE_PATTERNS = re.compile(
    r"\b(booking\s+portal|online\s+booking|appointment\s+scheduling|contact\s+form|"
    r"online\s+checkout|checkout|payment\s+(?:processing|gateway)|payments?|e-?commerce|"
    r"live\s+chat(?:\s+widget)?|user\s+accounts?|logins?|newsletter(?:\s+popups?)?|"
    r"public\s+comments?|comments?|multilingual(?:\s+support)?|blog|search|"
    r"(?:request|book|schedule|reserve)\s+(?:(?:an?|their|our)\s+)?(?:appointments?|tables?|free trial|consultation|demo|room|classes?|class)(?:\s+online)?|"
    r"(?:see|view|browse|display|show)\s+(?:(?:our|the|a)\s+)?menu|"
    r"table\s+(?:reservations?|booking)|online\s+ordering|appointment\s+requests?|"
    r"portfolio\s+filter|member\s+portal)\b",
    re.IGNORECASE,
)

# Separate only an explicit action and a second, independently qualified feature.
# In particular, never turn "Add search, not required" into confirmed work.
_LOCAL_PAIR = re.compile(
    rf"(?:[📌•]\s*)?(?:please\s+)?(?:add|include|keep|enable|build)\s+(?:(?:a|an|the)\s+)?"
    rf"{FEATURE_PATTERNS.pattern}(?P<separator>,\s*|\s+and\s+)"
    rf"(?:not|skip|exclude|avoid|omit|drop|perhaps)\s+"
    rf"(?:add\s+)?(?:(?:a|an|the)\s+)?{FEATURE_PATTERNS.pattern}",
    re.IGNORECASE,
)


def _local_feature_clauses(clause: Clause) -> list[Clause]:
    match = _LOCAL_PAIR.fullmatch(clause.text)
    if not match:
        return [clause]
    start, end = match.span("separator")
    return [
        Clause(clause.text[:start], clause.start, clause.start + start,
               clause.source_index, clause.source_label),
        Clause(clause.text[end:], clause.start + end, clause.end,
               clause.source_index, clause.source_label),
    ]


# Integrations
INTEGRATION_RE = re.compile(
    r"\b(ga[0-9]+|google\s+analytics|analytics|mailchimp|crm|stripe|paypal|hubspot|"
    r"hosting|domain|dns|zapier|webhooks?|api)\b",
    re.IGNORECASE,
)

# Content assets
CONTENT_ASSETS_RE = re.compile(
    r"\b(copy(?:writing)?|photos?|photography|images?|illustrations?|headshots?|logos?|media|videos?|brand\s+kit)\b",
    re.IGNORECASE,
)

# Audience
AUDIENCE_RE = re.compile(
    r"\b(customers?|visitors?|students?|parents?|businesses?|"
    r"readers?|clients?|members?|patients?|audience)\b",
    re.IGNORECASE,
)

# Design style (often vague!)
DESIGN_STYLE_VAGUE_RE = re.compile(
    r"\b(modern|fresh|clean|minimal|sharp|inviting|professional|simple|sleek|nice|welcoming|vibrant|polished)\b",
    re.IGNORECASE,
)
DESIGN_STYLE_CONCRETE_RE = re.compile(
    r"\b(brand\s+guidelines|style\s+guide|hex\s+colors?|typography|reference\s+site|figma)\b",
    re.IGNORECASE,
)

# Goal
GOAL_VAGUE_RE = re.compile(
    r"\b(?:(?:grow|boost|build|improve|increase|drive)\s+(?:(?:the|our|brand)\s+)?"
    r"(?:business|trust|traffic|sales|awareness|leads|visibility|conversions)|"
    r"(?:more|better)\s+(?:leads|sales|traffic)|(?:web|online|digital)\s+presence)\b",
    re.IGNORECASE,
)
GOAL_CONCRETE_RE = re.compile(
    r"\b(goal\s+is|objective\s+is|success\s+is|kpi|conversion\s+rate|increase\s+inquiries\s+by)\b",
    re.IGNORECASE,
)

# Scope reversal phrase inside a reply (e.g., "Actually let's add a blog after all.")
REVERSAL_ADD_RE = re.compile(
    r"\b(?:actually\s+)?(?:let'?s\s+)?(?:add|include|enable|keep|bring\s+back)\b",
    re.IGNORECASE,
)


def _detect_qualifier(text: str) -> Tuple[bool, bool, Optional[QualifierType]]:
    if intent.PENDING.search(text):
        return False, True, "uncertainty"
    has_neg = bool(NEGATION_RE.search(intent.BOUND.sub("", text)))
    has_cond = bool(CONDITION_RE.search(text))
    has_unc = bool(UNCERTAINTY_RE.search(text) or intent.WISH.search(text)) or text.rstrip().endswith("?")
    if has_neg:
        return True, (has_cond or has_unc), "negation"
    if has_cond:
        return False, True, "condition"
    if has_unc:
        return False, True, "uncertainty"
    return False, False, None


def _make_record(
    ev_id: str,
    field_id: str,
    status: str,
    value: str,
    source_text: str,
    start: int,
    end: int,
    source_index: int,
    source_label: str,
    has_negation: bool = False,
    has_condition: bool = False,
    qualifier: Optional[QualifierType] = None,
    confidence: float = 1.0,
    needs_review: bool = False,
) -> EvidenceRecord:
    # Trim whitespace while keeping exact Unicode code-point indices
    while start < end and source_text[start].isspace():
        start += 1
    while end > start and source_text[end - 1].isspace():
        end -= 1
    quote = source_text[start:end]
    return EvidenceRecord(
        id=ev_id,
        field_id=field_id,
        status=status,  # type: ignore[arg-type]
        value=value,
        quote=quote,
        span=Span(start=start, end=end),
        source_index=source_index,
        source_label=source_label,
        has_negation=has_negation,
        has_condition=has_condition,
        qualifier=qualifier,
        confidence=confidence,
        origin="rules",
        needs_review=needs_review,
    )


def _clean_page_names(raw_list: str) -> List[str]:
    parts = re.split(r"\s*,\s*|\s+and\s+", raw_list)
    names: List[str] = []
    for part in parts:
        cleaned = re.sub(r"^(?:and|with|include)\s+", "", part.strip(), flags=re.IGNORECASE)
        cleaned = re.sub(r"\s+pages?$", "", cleaned, flags=re.IGNORECASE).strip()
        if not cleaned:
            continue
        if cleaned.lower() in KNOWN_PAGE_NAMES or (cleaned[0].isupper() and cleaned.isalpha()):
            if cleaned not in names:
                names.append(cleaned)
    return names


def extract_evidence(sources: List[Tuple[int, str, str]]) -> Tuple[List[EvidenceRecord], List[Clause]]:
    """Run deterministic Layer A extraction across all ordered sources.

    Returns (evidence_records, unmatched_clauses) where unmatched_clauses can be
    passed to Layer B MiniLM paraphrase matching when rules_ml / full mode is active.
    """
    records: List[EvidenceRecord] = []
    unmatched: List[Clause] = []
    seen_fields: set[str] = set()
    counter = 0

    def next_id() -> str:
        nonlocal counter
        counter += 1
        return f"ev-{counter:03d}"

    for source_index, source_label, source_text in sources:
        clauses = split_clauses(source_text, source_index, source_label)
        for clause in (part for base in clauses for part in _local_feature_clauses(base)):
            matched_clause = False
            ctext = clause.text
            has_neg, has_cond_unc, qualifier = _detect_qualifier(ctext)

            def capture(field, value, unclear=False, manual=False):
                nonlocal matched_clause
                records.append(_make_record(
                    next_id(), field, "unclear" if unclear else "confirmed", value,
                    source_text, clause.start, clause.end, source_index, source_label,
                    has_condition=unclear and not manual,
                    qualifier=(qualifier or "uncertainty") if unclear else None,
                    needs_review=manual or unclear,
                ))
                seen_fields.add(field)
                matched_clause = True

            if intent.REFERENCE.search(ctext):
                capture("manual_review", "Reference or background only", True, True)
                continue
            if intent.ACCEPTANCE.search(ctext):
                capture("acceptance_criteria", ctext, has_cond_unc or has_neg)
                continue
            if len(clauses) == 1:
                target = intent.answer_target(records, sources, source_index, ctext)
                if target:
                    capture("features", target.value)
                    continue

            # 1. Explicit exclusion clause (negation applies to whole clause)
            #    Handle inline "without ..." separately if the clause also names pages.
            inline_excl_match = INLINE_EXCLUSION_RE.search(ctext)
            pages_match = (
                PAGES_LABEL_RE.search(ctext)
                or PAGES_BEFORE_WORD_RE.search(ctext)
                or PAGES_LIST_RE.search(ctext)
            )
            whole_clause_excl = (
                has_neg
                and not (pages_match and inline_excl_match and inline_excl_match.start() > pages_match.start())
                and not re.match(r"^\s*no\s+rush\b", ctext, re.IGNORECASE)
            )

            # 2. Pages extraction (skip if whole clause is negated)
            if pages_match and not whole_clause_excl:
                raw_pages = pages_match.group(1)
                # Cut off inline exclusion if it leaked into the capture
                cut = re.split(r"\b(?:without|except|excluding|no)\b", raw_pages, maxsplit=1, flags=re.IGNORECASE)[0]
                page_names = _clean_page_names(cut)
                if page_names:
                    status = "unclear" if has_cond_unc else "confirmed"
                    # Span covers the matched pages phrase (and any condition/uncertainty qualifier)
                    if has_cond_unc:
                        s, e = clause.start, clause.end
                    else:
                        s = clause.start + pages_match.start()
                        e = clause.start + pages_match.start() + len(pages_match.group(0))
                        # Ensure excluded tail after "without" isn't swallowed into confirmed pages span
                        excl_pos = source_text[s:e].lower().find(" without ")
                        if excl_pos != -1:
                            e = s + excl_pos
                    records.append(
                        _make_record(
                            next_id(),
                            "pages",
                            status,
                            ", ".join(page_names),
                            source_text,
                            s,
                            e,
                            source_index,
                            source_label,
                            has_negation=False,
                            has_condition=has_cond_unc,
                            qualifier=qualifier if has_cond_unc else None,
                        )
                    )
                    seen_fields.add("pages")
                    matched_clause = True

            if not whole_clause_excl:
                scope = intent.PAGE_SCOPE.search(ctext)
                if scope and not pages_match:
                    capture("pages", scope[0], has_cond_unc)
                purpose = intent.BUSINESS.search(ctext)
                if purpose and not GOAL_CONCRETE_RE.search(ctext):
                    capture("goal", purpose[0], has_cond_unc)

            # 3. Exclusions (whole clause OR inline "without ...")
            if whole_clause_excl:
                feat_matches = [m.group(0).strip() for m in FEATURE_PATTERNS.finditer(ctext)]
                excl_value = ", ".join(dict.fromkeys(feat_matches)) if feat_matches else ctext
                records.append(
                    _make_record(
                        next_id(),
                        "exclusions",
                        "unclear" if has_cond_unc else "excluded",
                        excl_value,
                        source_text,
                        clause.start,
                        clause.end,
                        source_index,
                        source_label,
                        has_negation=True,
                        has_condition=has_cond_unc,
                        qualifier="negation",
                    )
                )
                seen_fields.add("exclusions")
                matched_clause = True
            elif inline_excl_match and not re.match(r"^no\s+rush\b", inline_excl_match.group(0), re.IGNORECASE):
                s = clause.start + inline_excl_match.start()
                e = clause.start + inline_excl_match.end()
                excl_text = inline_excl_match.group(1).strip()
                feat_matches = [m.group(0).strip() for m in FEATURE_PATTERNS.finditer(excl_text)]
                excl_value = ", ".join(dict.fromkeys(feat_matches)) if feat_matches else excl_text
                records.append(
                    _make_record(
                        next_id(),
                        "exclusions",
                        "unclear" if has_cond_unc else "excluded",
                        excl_value,
                        source_text,
                        s,
                        e,
                        source_index,
                        source_label,
                        has_negation=True,
                        has_condition=False,
                        qualifier="negation",
                    )
                )
                seen_fields.add("exclusions")
                matched_clause = True

            # Positive facts must never come from an inline exclusion tail.
            if inline_excl_match and inline_excl_match.start() and not whole_clause_excl:
                ctext = ctext[:inline_excl_match.start()]

            # 4. Launch date extraction (firm vs tentative/conditional vs vague timeline)
            date_match = FULL_DATE_RE.search(ctext)
            vague_time_match = VAGUE_TIMELINE_RE.search(ctext) or intent.RELATIVE_DATE.search(ctext)
            asset_deadline = re.search(
                r"\b(?:logo|copy|photos?|content|assets?|payment|invoice|meeting|draft|review)\b", ctext, re.I
            ) and not re.search(r"\b(?:launch|go live|go-live|release)\b", ctext, re.I)
            if date_match and not whole_clause_excl and not asset_deadline:
                ambiguous_date = (
                    not calendar_date(date_match.group())
                    or len(FULL_DATE_RE.findall(ctext)) > 1
                    or re.search(r"\b(?:either|between|or|not before|after|earliest)\b", ctext, re.I)
                )
                status = "unclear" if has_cond_unc or ambiguous_date else "confirmed"
                records.append(
                    _make_record(
                        next_id(),
                        "launch_date",
                        status,
                        date_match.group(0).strip(),
                        source_text,
                        clause.start,
                        clause.end,
                        source_index,
                        source_label,
                        has_negation=False,
                        has_condition=bool(has_cond_unc or ambiguous_date),
                        qualifier=qualifier if has_cond_unc else ("vague" if ambiguous_date else None),
                    )
                )
                seen_fields.add("launch_date")
                matched_clause = True
            elif vague_time_match and not whole_clause_excl and not asset_deadline:
                records.append(
                    _make_record(
                        next_id(),
                        "launch_date",
                        "unclear",
                        vague_time_match.group(0).strip(),
                        source_text,
                        clause.start,
                        clause.end,
                        source_index,
                        source_label,
                        has_negation=False,
                        has_condition=True,
                        qualifier="vague",
                    )
                )
                seen_fields.add("launch_date")
                matched_clause = True

            # 5. Owner extraction
            owner_match = OWNER_RE.search(ctext)
            if not owner_match and not re.match(r"(?i)^(?:who|what|maybe|someone|nobody|everyone|he|she|they|we|it|the|our|my)\b", ctext):
                owner_match = _AUTHORITY.fullmatch(ctext)
            if owner_match and not whole_clause_excl:
                owner_name = (owner_match.group(1) or owner_match.group(2) or "").strip()
                if owner_name:
                    status = "unclear" if has_cond_unc else "confirmed"
                    records.append(
                        _make_record(
                            next_id(),
                            "owner",
                            status,
                            owner_name,
                            source_text,
                            clause.start,
                            clause.end,
                            source_index,
                            source_label,
                            has_negation=False,
                            has_condition=has_cond_unc,
                            qualifier=qualifier if has_cond_unc else None,
                        )
                    )
                    seen_fields.add("owner")
                    matched_clause = True

            # 6. Budget extraction
            budget_match = BUDGET_RE.search(ctext)
            if budget_match and not whole_clause_excl and (BUDGET_CONTEXT_RE.search(ctext) or "$" in ctext or "£" in ctext or "€" in ctext or "₹" in ctext):
                ambiguous_amount = len(BUDGET_RE.findall(ctext)) > 1 or re.search(
                    r"\b(?:between|per month|monthly|per year|annual|yearly)\b"
                    r"|\d\s*(?:to|[-–])\s*[$£€₹]?\d", ctext, re.I
                )
                # The upper bound is a fact, but not a promise to spend it.
                # Bind comparison words near this amount, not unrelated performance targets.
                prefix = ctext[:budget_match.start()]
                bounds = list(intent.BOUND.finditer(prefix))
                bound = bounds[-1] if bounds and len(prefix) - bounds[-1].end() < 26 else None
                amount = budget_match.group().strip()
                if bound:
                    amount = f"{bound.group()} {amount}"
                status = "unclear" if has_cond_unc or ambiguous_amount else "confirmed"
                records.append(
                    _make_record(
                        next_id(),
                        "budget",
                        status,
                        amount,
                        source_text,
                        clause.start,
                        clause.end,
                        source_index,
                        source_label,
                        has_negation=False,
                        has_condition=bool(has_cond_unc or ambiguous_amount),
                        qualifier=qualifier if has_cond_unc else ("vague" if ambiguous_amount else None),
                    )
                )
                seen_fields.add("budget")
                matched_clause = True

            elif not budget_match and intent.PENDING.search(ctext) and re.search(r"\bbudget\b", ctext, re.I):
                capture("budget", ctext, True)

            # 7. Interactive features (skip if negated — already captured as exclusion)
            if not whole_clause_excl:
                # Ignore any feature inside an inline exclusion tail
                feat_hits = list(dict.fromkeys(m.group(0).strip() for m in FEATURE_PATTERNS.finditer(ctext)))
                email = EMAIL_ONLY.search(ctext)
                if email:
                    feat_hits.append(email.group())
                if FORM_FIELDS.fullmatch(ctext) or FORM_RECIPIENT.fullmatch(ctext):
                    feat_hits.append(ctext)
                if feat_hits:
                    status = "unclear" if has_cond_unc else "confirmed"
                    records.append(
                        _make_record(
                            next_id(),
                            "features",
                            status,
                            ", ".join(feat_hits),
                            source_text,
                            clause.start,
                            clause.end,
                            source_index,
                            source_label,
                            has_negation=False,
                            has_condition=has_cond_unc,
                            qualifier=qualifier if has_cond_unc else None,
                        )
                    )
                    seen_fields.add("features")
                    matched_clause = True

            # 8. Integrations
            if not whole_clause_excl:
                integ_hits = list(dict.fromkeys(m.group(0).strip() for m in INTEGRATION_RE.finditer(ctext)))
                if integ_hits:
                    status = "unclear" if has_cond_unc else "confirmed"
                    records.append(
                        _make_record(
                            next_id(),
                            "integrations",
                            status,
                            ", ".join(integ_hits),
                            source_text,
                            clause.start,
                            clause.end,
                            source_index,
                            source_label,
                            has_negation=False,
                            has_condition=has_cond_unc,
                            qualifier=qualifier if has_cond_unc else None,
                        )
                    )
                    seen_fields.add("integrations")
                    matched_clause = True

            # 9. Content assets
            asset_owner = intent.ASSET_OWNER.search(ctext)
            if not whole_clause_excl and (CONTENT_ASSETS_RE.search(ctext) or asset_owner):
                status = "unclear" if has_cond_unc else "confirmed"
                asset_hits = list(dict.fromkeys(m.group(0).strip() for m in CONTENT_ASSETS_RE.finditer(ctext)))
                records.append(
                    _make_record(
                        next_id(),
                        "content_assets",
                        status,
                        ctext if asset_owner else ", ".join(asset_hits),
                        source_text,
                        clause.start,
                        clause.end,
                        source_index,
                        source_label,
                        has_negation=False,
                        has_condition=has_cond_unc,
                        qualifier=qualifier if has_cond_unc else None,
                    )
                )
                seen_fields.add("content_assets")
                matched_clause = True

            # 10. Audience (avoid false hit on "people" when paired with "trust")
            # A group must be described as the intended audience, not merely mentioned.
            audience_context = re.search(
                r"\b(?:for|target(?:ing)?|audience|aimed at|intended for|designed for)\b", ctext, re.I
            )
            readership = _READERSHIP.fullmatch(ctext)
            if not whole_clause_excl and (readership or (
                audience_context and AUDIENCE_RE.search(ctext)
                and not re.search(r"\bowner\b", ctext, re.IGNORECASE)
            )):
                aud_hits = ([readership.group("group")] if readership else
                            list(dict.fromkeys(m.group(0).strip() for m in AUDIENCE_RE.finditer(ctext))))
                if readership and re.search(r"\b(?:may|should|would)\b", ctext, re.I):
                    has_cond_unc, qualifier = True, "uncertainty"
                status = "unclear" if has_cond_unc else "confirmed"
                records.append(
                    _make_record(
                        next_id(),
                        "audience",
                        status,
                        ", ".join(aud_hits),
                        source_text,
                        clause.start,
                        clause.end,
                        source_index,
                        source_label,
                        has_negation=False,
                        has_condition=has_cond_unc,
                        qualifier=qualifier if has_cond_unc else None,
                    )
                )
                seen_fields.add("audience")
                matched_clause = True

            # 11. Design style (vague descriptors => unclear, never confirmed)
            if not whole_clause_excl and (not matched_clause or DESIGN_STYLE_VAGUE_RE.search(ctext)):
                if DESIGN_STYLE_CONCRETE_RE.search(ctext):
                    records.append(
                        _make_record(
                            next_id(),
                            "design_style",
                            "unclear" if has_cond_unc else "confirmed",
                            ctext,
                            source_text,
                            clause.start,
                            clause.end,
                            source_index,
                            source_label,
                            has_negation=False,
                            has_condition=has_cond_unc,
                            qualifier=qualifier if has_cond_unc else None,
                        )
                    )
                    seen_fields.add("design_style")
                    matched_clause = True
                elif DESIGN_STYLE_VAGUE_RE.search(ctext) and not pages_match and not date_match and not budget_match:
                    vague_hits = list(dict.fromkeys(m.group(0).strip() for m in DESIGN_STYLE_VAGUE_RE.finditer(ctext)))
                    records.append(
                        _make_record(
                            next_id(),
                            "design_style",
                            "unclear",
                            ", ".join(vague_hits),
                            source_text,
                            clause.start,
                            clause.end,
                            source_index,
                            source_label,
                            has_negation=False,
                            has_condition=True,
                            qualifier="vague",
                        )
                    )
                    seen_fields.add("design_style")
                    matched_clause = True

            # 12. Goal (vague => unclear, concrete => confirmed)
            if not whole_clause_excl:
                if GOAL_CONCRETE_RE.search(ctext):
                    records.append(
                        _make_record(
                            next_id(),
                            "goal",
                            "unclear" if has_cond_unc else "confirmed",
                            ctext,
                            source_text,
                            clause.start,
                            clause.end,
                            source_index,
                            source_label,
                            has_negation=False,
                            has_condition=has_cond_unc,
                            qualifier=qualifier if has_cond_unc else None,
                        )
                    )
                    seen_fields.add("goal")
                    matched_clause = True
                elif GOAL_VAGUE_RE.search(ctext):
                    records.append(
                        _make_record(
                            next_id(),
                            "goal",
                            "unclear",
                            GOAL_VAGUE_RE.search(ctext).group(0).strip(),  # type: ignore[union-attr]
                            source_text,
                            clause.start,
                            clause.end,
                            source_index,
                            source_label,
                            has_negation=False,
                            has_condition=True,
                            qualifier="vague",
                        )
                    )
                    seen_fields.add("goal")
                    matched_clause = True

            if not matched_clause:
                unmatched.append(clause)
                if re.search(r"\w", ctext) and not re.fullmatch(r"(?:hi|hello|thanks|thank you|ok|okay)[! ]*", ctext, re.I):
                    capture("manual_review", "Needs interpretation", True, True)

    # Emit explicit missing records with quote=None, span=None, source_index=None
    for field_id in CANONICAL_FIELDS:
        if field_id not in seen_fields:
            records.append(
                EvidenceRecord(
                    id=next_id(),
                    field_id=field_id,
                    status="missing",
                    value=None,
                    quote=None,
                    span=None,
                    source_index=None,
                    source_label=None,
                    has_negation=False,
                    has_condition=False,
                    qualifier=None,
                    confidence=1.0,
                    origin="rules",
                    needs_review=False,
                )
            )

    return records, unmatched


def is_tentative_change(record: EvidenceRecord) -> bool:
    """Return True if a record carries tentative/conditional phrasing."""
    if record.status == "unclear" or record.has_condition:
        return True
    if record.quote and TENTATIVE_CHANGE_RE.search(record.quote):
        return True
    return False
