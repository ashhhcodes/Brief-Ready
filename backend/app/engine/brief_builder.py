"""Builds draft brief, checklist, dependencies, open decisions, and <=5 questions."""

from __future__ import annotations

import json
from functools import lru_cache
from typing import Dict, List, Tuple

from .intent import contextual_parent
from ..config import (
    CANONICAL_FIELDS,
    FIELD_LABELS,
    FIELD_PRIORITY,
    MAX_QUESTIONS,
    TEMPLATES_PATH,
)
from ..schemas import (
    ChecklistItem,
    ConflictRecord,
    DependencyLink,
    DraftBriefItem,
    EvidenceRecord,
    OpenDecision,
    QuestionItem,
    QuestionReason,
)
from .decisions import contact_question

TASK_TEMPLATES = {
    "acceptance_criteria": "Verify acceptance criteria: {val}",
    "pages": "Review and structure pages: {val}",
    "features": "Scope confirmed feature: {val}",
    "launch_date": "Plan launch milestone: {val}",
    "owner": "Confirm review workflow with owner: {val}",
    "budget": "Align scope estimate to budget: {val}",
    "goal": "Align brief around confirmed goal: {val}",
    "audience": "Tailor copy direction for audience: {val}",
    "design_style": "Apply confirmed brand references: {val}",
    "content_assets": "Track confirmed copy/media assets: {val}",
    "integrations": "Plan confirmed integration: {val}",
}

@lru_cache(maxsize=1)
def load_templates() -> Dict:
    with TEMPLATES_PATH.open("r", encoding="utf-8") as fh:
        return json.load(fh)


def get_template_question(field_id: str, reason: QuestionReason) -> str:
    data = load_templates()
    field_entry = data.get("fields", {}).get(field_id, {})
    if reason == "manual_review":
        return data.get("neutral_fallback", "Could you clarify or manually classify this point?")
    if reason == "unclear":
        return field_entry.get("unclear") or field_entry.get("missing") or data.get("neutral_fallback", "")
    return field_entry.get("missing") or data.get("neutral_fallback", "")


def get_conflict_question(conflict: ConflictRecord, evidence_by_id: Dict[str, EvidenceRecord]) -> str:
    data = load_templates()
    tpl = data.get(
        "conflict_template",
        'Your earlier message noted "{existing_quote}" ({existing_source}), and a later reply noted "{incoming_quote}" ({incoming_source}). Which should we keep?',
    )
    ex = evidence_by_id.get(conflict.existing_evidence_id)
    inc = evidence_by_id.get(conflict.incoming_evidence_id)
    existing_source = (ex.source_label if ex and ex.source_label else f"source {conflict.existing_source_index}")
    incoming_source = (inc.source_label if inc and inc.source_label else f"source {conflict.incoming_source_index}")
    return tpl.format(
        existing_quote=conflict.existing_quote,
        existing_source=existing_source,
        incoming_quote=conflict.incoming_quote,
        incoming_source=incoming_source,
    )


def build_brief_and_questions(
    evidence: List[EvidenceRecord],
    conflicts: List[ConflictRecord],
) -> Tuple[
    List[DraftBriefItem],
    List[ChecklistItem],
    List[DependencyLink],
    List[OpenDecision],
    List[QuestionItem],
]:
    """Assemble all downstream brief artifacts without inventing any commitments."""
    evidence_by_id = {e.id: e for e in evidence}
    by_field: Dict[str, List[EvidenceRecord]] = {}
    for rec in evidence:
        by_field.setdefault(rec.field_id, []).append(rec)

    open_conflict_by_field: Dict[str, List[ConflictRecord]] = {}
    for cf in conflicts:
        if cf.resolution_status == "open":
            open_conflict_by_field.setdefault(cf.field_id, []).append(cf)
            if cf.kind == "scope_reversal" and cf.field_id == "exclusions":
                open_conflict_by_field.setdefault("features", []).append(cf)

    fields = CANONICAL_FIELDS + [f for f in ("acceptance_criteria", "manual_review") if f in by_field]

    def confirmed_ids(rows):
        ids = []
        for row in rows:
            parent = contextual_parent(row, evidence)
            if parent:
                ids.append(parent.id)
            ids.append(row.id)
        return list(dict.fromkeys(ids))

    # 1. Draft brief (confirmed/excluded show value; missing/unclear/conflicted show "To be confirmed")
    draft_brief: List[DraftBriefItem] = []
    for field_id in fields:
        recs = by_field.get(field_id, [])
        label = FIELD_LABELS.get(field_id, field_id)
        if field_id in open_conflict_by_field:
            # Show "To be confirmed" and reference ALL conflicting evidence IDs side by side
            ev_ids = [r.id for r in recs if r.status != "missing"]
            draft_brief.append(
                DraftBriefItem(
                    field_id=field_id,
                    label=label,
                    status="unclear",
                    text="To be confirmed",
                    evidence_ids=ev_ids,
                )
            )
            continue

        confirmed = [r for r in recs if r.status == "confirmed"]
        excluded = [r for r in recs if r.status == "excluded"]
        unclear = [r for r in recs if r.status == "unclear"]

        if field_id == "exclusions" and excluded:
            values = list(dict.fromkeys(r.value or r.quote or "" for r in excluded))
            draft_brief.append(
                DraftBriefItem(
                    field_id=field_id,
                    label=label,
                    status="excluded",
                    text="Out of scope: " + "; ".join(v for v in values if v),
                    evidence_ids=[r.id for r in excluded],
                )
            )
        elif confirmed:
            values = list(dict.fromkeys(r.value or r.quote or "" for r in confirmed))
            draft_brief.append(
                DraftBriefItem(
                    field_id=field_id,
                    label=label,
                    status="confirmed",
                    text="; ".join(v for v in values if v),
                    evidence_ids=confirmed_ids(confirmed),
                )
            )
        elif unclear:
            draft_brief.append(
                DraftBriefItem(
                    field_id=field_id,
                    label=label,
                    status="unclear",
                    text="To be confirmed",
                    evidence_ids=[r.id for r in unclear],
                )
            )
        else:
            missing_ids = [r.id for r in recs if r.status == "missing"]
            draft_brief.append(
                DraftBriefItem(
                    field_id=field_id,
                    label=label,
                    status="missing",
                    text="To be confirmed",
                    evidence_ids=missing_ids,
                )
            )

    # 2. Checklist (ONLY from confirmed evidence — NEVER from missing/unclear/excluded!)
    #    Human must approve every commitment (approved_by_human=False always).
    checklist: List[ChecklistItem] = []
    dependencies: List[DependencyLink] = []

    for field_id in fields:
        if field_id == "exclusions":
            continue
        recs = [r for r in by_field.get(field_id, []) if r.status == "confirmed" and r.source_index is not None]
        if not recs:
            continue
        primary = recs[0]
        field_conflicts = open_conflict_by_field.get(field_id, [])
        task_id = f"task-{field_id.replace('_', '-')}"
        status = "suspended" if field_conflicts else "proposed"
        ev_ids = confirmed_ids(recs)
        for cf in field_conflicts:
            if cf.existing_evidence_id not in ev_ids:
                ev_ids.append(cf.existing_evidence_id)
            if cf.incoming_evidence_id not in ev_ids:
                ev_ids.append(cf.incoming_evidence_id)

        val = "; ".join(dict.fromkeys(r.value or r.quote or "" for r in recs))
        title = TASK_TEMPLATES.get(field_id, "Review confirmed {val}").format(val=val)
        checklist.append(
            ChecklistItem(
                id=task_id,
                field_id=field_id,
                title=title,
                status=status,  # type: ignore[arg-type]
                evidence_ids=ev_ids,
                source_index=primary.source_index,  # type: ignore[arg-type]
                approved_by_human=False,
            )
        )

        if field_conflicts:
            cf = field_conflicts[0]
            dependencies.append(
                DependencyLink(
                    source_index=primary.source_index,  # type: ignore[arg-type]
                    field_id=field_id,
                    affected_task_ids=[task_id],
                    reason=f"Suspended due to open {cf.kind} (conflict {cf.id})",
                )
            )

    # 3. Open decisions & prioritised questions (conflicts FIRST, deduplicated, MAX 5)
    open_decisions: List[OpenDecision] = []
    candidate_questions: List[Tuple[int, int, QuestionItem]] = []
    seen_q_keys: set[Tuple[str, str]] = set()
    dec_counter = 0

    def next_dec_id() -> str:
        nonlocal dec_counter
        dec_counter += 1
        return f"dec-{dec_counter:03d}"

    # Tier 0: Open conflicts (highest priority!)
    for cf in conflicts:
        if cf.resolution_status != "open":
            continue
        key = (cf.field_id, "conflict")
        open_decisions.append(
            OpenDecision(
                id=next_dec_id(),
                field_id=cf.field_id,
                reason="conflict",
                summary=cf.summary,
                related_evidence_ids=[cf.existing_evidence_id, cf.incoming_evidence_id],
                related_conflict_id=cf.id,
            )
        )
        if key not in seen_q_keys:
            seen_q_keys.add(key)
            candidate_questions.append(
                (
                    0,
                    FIELD_PRIORITY.get(cf.field_id, 50),
                    QuestionItem(
                        id="q-tmp",
                        field_id=cf.field_id,
                        priority=1,
                        reason="conflict",
                        question=get_conflict_question(cf, evidence_by_id),
                        example_ids=[],
                        origin="template",
                    ),
                )
            )

    # Tier 1: Unclear / conditional fields (skip if already conflicted)
    for field_id in fields:
        if field_id in open_conflict_by_field:
            continue
        recs = by_field.get(field_id, [])
        confirmed = [r for r in recs if r.status == "confirmed"]
        unclear = [r for r in recs if r.status == "unclear"]
        if field_id == "manual_review":
            open_decisions.append(OpenDecision(
                id=next_dec_id(), field_id=field_id, reason="manual_review",
                summary="Review unmapped statements before sharing the brief.",
                related_evidence_ids=[r.id for r in unclear],
            ))
            continue
        # One confirmed action cannot settle a different tentative action.
        if field_id == "features" and confirmed:
            settled = {
                v.strip().casefold() for r in confirmed
                for v in (r.value or "").split(",")
            }
            unclear = [
                r for r in unclear if any(
                    v.strip().casefold() not in settled for v in (r.value or "").split(",")
                )
            ]
        if unclear and (not confirmed or field_id == "features"):
            question_text = get_template_question(field_id, "unclear")
            if field_id == "acceptance_criteria":
                question_text = "Which tests must pass before you sign off?"
            if field_id == "features":
                pending = list(dict.fromkeys(
                    v.strip() for r in unclear for v in (r.value or "").split(",")
                    if v.strip() and (not confirmed or v.strip().casefold() not in settled)
                ))
                if pending and len(", ".join(pending)) < 140:
                    question_text = f"Should we include {', '.join(pending)} at launch or leave it out?"
            key = (field_id, "unclear")
            open_decisions.append(
                OpenDecision(
                    id=next_dec_id(),
                    field_id=field_id,
                    reason="unclear",
                    summary=question_text,
                    related_evidence_ids=[r.id for r in unclear],
                )
            )
            if key not in seen_q_keys:
                seen_q_keys.add(key)
                candidate_questions.append(
                    (
                        1,
                        FIELD_PRIORITY.get(field_id, 50),
                        QuestionItem(
                            id="q-tmp",
                            field_id=field_id,
                            priority=1,
                            reason="unclear",
                            question=question_text,
                            example_ids=[],
                            origin="template",
                        ),
                    )
                )

    # Tier 2: Missing core fields
    for field_id in fields:
        if field_id in open_conflict_by_field:
            continue
        recs = by_field.get(field_id, [])
        if recs and all(r.status == "missing" for r in recs):
            key = (field_id, "missing")
            open_decisions.append(
                OpenDecision(
                    id=next_dec_id(),
                    field_id=field_id,
                    reason="missing",
                    summary=f"{FIELD_LABELS.get(field_id, field_id)} was not specified.",
                    related_evidence_ids=[r.id for r in recs],
                )
            )
            if key not in seen_q_keys:
                seen_q_keys.add(key)
                candidate_questions.append(
                    (
                        2,
                        FIELD_PRIORITY.get(field_id, 50),
                        QuestionItem(
                            id="q-tmp",
                            field_id=field_id,
                            priority=1,
                            reason="missing",
                            question=get_template_question(field_id, "missing"),
                            example_ids=[],
                            origin="template",
                        ),
                    )
                )

    contact = contact_question(evidence)
    if contact and "features" not in open_conflict_by_field:
        # Reuse the existing features slot. Never promote a Contact page to a form.
        candidate_questions = [entry for entry in candidate_questions if (entry[2].field_id, entry[2].reason) != ("features", "missing")]
        open_decisions = [d for d in open_decisions if (d.field_id, d.reason) != ("features", "missing")]
        related = [r.id for r in evidence if r.field_id in ("pages", "features") and r.quote]
        open_decisions.append(OpenDecision(
            id=next_dec_id(), field_id="features", reason="missing",
            summary=contact, related_evidence_ids=related,
        ))
        candidate_questions.append((2, 0, QuestionItem(
            id="q-tmp", field_id="features", priority=1, reason="missing",
            question=contact, example_ids=[], origin="template",
        )))

    # Resolve conflicts first, then active uncertainty about concrete scope.
    # A vague visual preference should never displace a missing launch decision.
    def priority(item: Tuple[int, int, QuestionItem]) -> Tuple[int, int]:
        _, rank, question = item
        if question.reason == "conflict":
            return 0, rank
        if contact and question.question == contact:
            return 1, 0
        if question.reason == "unclear" and question.field_id in {
            "launch_date", "owner", "pages", "features", "exclusions"
        }:
            return 1, rank
        return 2, rank

    candidate_questions.sort(key=priority)
    questions: List[QuestionItem] = []
    for idx, (_, _, q_item) in enumerate(candidate_questions[:MAX_QUESTIONS], start=1):
        questions.append(
            q_item.model_copy(update={"id": f"q-{idx:03d}", "priority": idx})
        )

    return draft_brief, checklist, dependencies, open_decisions, questions
