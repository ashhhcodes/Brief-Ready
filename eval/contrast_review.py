"""Synthetic local-scope checks. No models, client messages or evaluation split."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from backend.app.engine.pipeline import run_review
from backend.app.schemas import ReviewRequest

PAIRS = (("search", "blog"), ("login", "checkout"), ("newsletter", "payments"),
         ("live chat", "user accounts"), ("blog", "search"), ("checkout", "login"))
VARIANTS = ((" but no ", "excluded"), (", not ", "excluded"), (" and skip ", "excluded"),
            (", exclude ", "excluded"), (" and perhaps ", "unclear"), (" and maybe ", "unclear"))


def measure():
    counts = {cue.strip(): 0 for cue, _ in VARIANTS}
    groups = 0
    for first, second in PAIRS:
        passed = 0
        for cue, expected in VARIANTS:
            text = f"📌 Add {first}{cue}{second}."
            result = run_review(ReviewRequest(request_id="contrast", revision=1,
                                               original_text=text, mode="rules_only"))
            rows = [e for e in result.evidence if e.quote]
            if ({(e.value, e.status) for e in rows} == {(first, "confirmed"), (second, expected)}
                    and all(e.span and text[e.span.start:e.span.end] == e.quote for e in rows)
                    and len(result.checklist) == 1 and first in result.checklist[0].title
                    and second not in result.checklist[0].title):
                counts[cue.strip()] += 1
                passed += 1
        groups += int(passed == len(VARIANTS))
    return dict(correct=sum(counts.values()), total=len(PAIRS) * len(VARIANTS),
                consistent_groups=groups, groups=len(PAIRS), correct_per_cue=counts)


if __name__ == "__main__":
    report = measure()
    print(json.dumps(report, indent=2))
    sys.exit(int(report["correct"] != report["total"]))
