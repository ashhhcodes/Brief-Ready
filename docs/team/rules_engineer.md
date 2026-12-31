# Role Playbook: Rules Engineer (Layer A)

Load on demand when editing `clause_splitter.py`, `extractor.py`, `conflicts.py`, `verifier.py`, or `brief_builder.py`.

## Clause Splitting & Exact Offsets
- **Never mutate source text before computing spans** (no lowercasing, no stripping, no unicode normalization like NFC/NFKC on the indexed string).
- Always track absolute `[start, end)` Python Unicode code-point indices into the untouched source string.
- Trim leading/trailing whitespace by advancing `start` / retreating `end`—never `.strip()` without adjusting offsets.
- Preserve punctuation cues (`?`, `.`, `;`, `\n`, contrasting conjunctions like `but`, `however`, `although`, `except`, `instead`).

## Negation & Condition Attachment
- Keep negation triggers (`no`, `not`, `without`, `don't`, `do not`, `won't`, `never`, `exclude`, `skip`, `avoid`) in the **same clause and quote** as the verb/object they negate.
- Keep uncertainty/condition triggers (`if`, `might`, `maybe`, `possibly`, `perhaps`, `tentative`, `could`, `depending on`, `unless`, `subject to`, `tbd`) in the **same clause and quote** as the commitment they qualify.
- A clause containing a condition/uncertainty cue on a date/scope/owner/budget must produce `status: "unclear"` (never `confirmed`).
- A clause containing a negation on a feature/page/deliverable must produce `status: "excluded"` (never `confirmed`).

## Conflict & Tentative-Change Rules
- Compare incoming reply (`source_index >= 1`) against earlier confirmed evidence for the same `field_id`.
- **Tentative change** (`maybe`/`might`/`possibly`/`perhaps`/`could`/`?`/`instead` with uncertainty): keep confirmed record intact, emit `ConflictRecord(kind="tentative_change")`, keep **both** quotes side by side, mark dependent tasks `suspended`.
- **Direct contradiction** (different firm date, different owner, confirmed feature later excluded or vice versa): emit `ConflictRecord(kind="direct_contradiction")` or `scope_reversal`, mark dependent tasks `suspended`.
- **Missing field invariant:** Always emit `quote: null, span: null, source_index: null` when a required brief field has zero evidence.

## Repeated Quotes & Emoji Safety
- Repeated identical substrings (e.g., `"Maybe"` twice or `"Contact"` in two places) are disambiguated exclusively by `[start, end)`.
- Always test with multi-code-unit emojis (`🚀`, `📅`, `✅`, `🎉`, `👩‍💻`) before the quoted phrase.

## `POST /check` Scope Guard
- Zero ML, zero LLM.
- Reject (`severity: "block"`) if:
  - Any cited span fails `source[start:end] == quote` or violates `missing` null rules.
  - `cited_revision < latest_revision` (`STALE_REVISION`).
  - Item commits a field with an open conflict (`OPEN_CONFLICT`).
  - Item introduces an excluded feature (`EXCLUDED_SCOPE`).
  - Item asserts an unapproved functional build action (e.g., `"Build a contact form"`) when cited evidence only names a page (`"Contact"`).
