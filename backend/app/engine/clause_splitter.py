"""Deterministic clause splitter preserving exact Python Unicode code-point offsets."""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import List

# Split on newlines, semicolons, or sentence-ending punctuation followed by whitespace.
# Keep '?' attached to its clause so tentative question phrasing stays intact!
_SENTENCE_SPLIT_RE = re.compile(r"(?:\r?\n)+|(?<=[.!;])\s+|(?<=\?)\s+")

# Also split on strong contrasting conjunctions when preceded by comma/space so
# negation/conditions remain attached to their own verb phrase.
_CONTRAST_SPLIT_RE = re.compile(r"(?:,\s+(?=(?:but|however|although|except|no|without|maybe|possibly)\b)"
    r"|\s+(?:but|however)\s+(?=(?:no|not|without|never|skip|exclude|don['’]?t|do not|add|include|keep|maybe|we)\b)"
    r"|\s+and\s+(?=(?:no|without|maybe|possibly|don['’]?t|do not)\b))", re.IGNORECASE)


@dataclass(frozen=True)
class Clause:
    text: str
    start: int  # Python Unicode code-point start (inclusive)
    end: int  # Python Unicode code-point end (exclusive)
    source_index: int
    source_label: str


def _trimmed_slice(source: str, start: int, end: int) -> tuple[int, int, str]:
    """Advance start / retreat end to drop surrounding whitespace without losing offsets."""
    while start < end and source[start].isspace():
        start += 1
    while end > start and source[end - 1].isspace():
        end -= 1
    return start, end, source[start:end]


def _strip_trailing_period(source: str, start: int, end: int) -> tuple[int, int, str]:
    """Drop trailing period/semicolon only for quote cleanliness while preserving '?'."""
    s, e, txt = _trimmed_slice(source, start, end)
    while e > s and source[e - 1] in ".;":
        e -= 1
    return _trimmed_slice(source, s, e)


def split_clauses(source_text: str, source_index: int, source_label: str) -> List[Clause]:
    """Split untouched source_text into Clause objects with exact [start, end) offsets."""
    if not source_text:
        return []

    clauses: List[Clause] = []
    pos = 0
    for match in _SENTENCE_SPLIT_RE.finditer(source_text):
        # A monetary abbreviation is part of the same clause, including the
        # budget qualifier. Never rewrite text or shift source offsets.
        if (source_text[max(0, match.start() - 3):match.start()].casefold() == "rs."
                and source_text[match.end():match.end()+1].isdigit()):
            continue
        seg_start, seg_end = pos, match.start()
        _append_subclauses(source_text, seg_start, seg_end, source_index, source_label, clauses)
        pos = match.end()

    if pos < len(source_text):
        _append_subclauses(source_text, pos, len(source_text), source_index, source_label, clauses)

    return clauses


def _append_subclauses(
    source: str,
    seg_start: int,
    seg_end: int,
    source_index: int,
    source_label: str,
    out: List[Clause],
) -> None:
    sub_pos = seg_start
    segment = source[seg_start:seg_end]
    for cmatch in _CONTRAST_SPLIT_RE.finditer(segment):
        abs_split = seg_start + cmatch.start()
        # "If possible, no checkout" is one conditional statement.
        if re.search(r"\b(?:if|unless|provided|depending|subject to)\b", source[sub_pos:abs_split], re.I):
            continue
        abs_next = seg_start + cmatch.end()
        s, e, txt = _strip_trailing_period(source, sub_pos, abs_split)
        if txt:
            out.append(Clause(text=txt, start=s, end=e, source_index=source_index, source_label=source_label))
        sub_pos = abs_next

    s, e, txt = _strip_trailing_period(source, sub_pos, seg_end)
    if txt:
        out.append(Clause(text=txt, start=s, end=e, source_index=source_index, source_label=source_label))
