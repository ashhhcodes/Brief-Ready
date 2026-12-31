# Evaluation Dataset Specification (`data/eval/`)

20 synthetic, team-written sample website briefs — **4 per category**:
1. `vague` — underspecified goals/style/scope ("make it nice and modern", "something simple")
2. `exclusions` — explicit negations ("no checkout", "without a blog", "don't add logins")
3. `paraphrases` — natural phrasing that tests Layer B MiniLM paraphrase-to-field matching
4. `conflicts` — multi-reply R1/R2/R3 contradictions and tentative date/owner/scope changes
5. `conditions` — conditional commitments (`if`, `might`, `maybe`, `depending on`)

## Split Rules
- **`dev` (15 cases, 3 per category):** Used to iterate on rules and tune `MIN_MATCH_SCORE` / `MIN_MATCH_MARGIN`.
- **`held_out` (5 cases, 1 per category):** Frozen. Run **once** after all threshold tuning and rules changes are complete.
- **Zero overlap:** None of the cases in `data/eval/` may share exact text, names, dates, or example prompts with `data/question_examples.json`.

See [`eval_spec.json`](eval_spec.json) for the structured 20-case skeleton ready for full manual curation and labeling.
