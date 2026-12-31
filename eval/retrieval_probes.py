"""Author-labelled development probes, independent of the 20 original briefs."""

import inspect
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from backend.app.ml.retriever import HybridRRFRetriever  # noqa: E402

# Field, decision state, retrieval context, desired question intent.
PROBES = [
    ("budget", "missing", "approved spending ceiling", "confirm_budget_ceiling"),
    ("budget", "unclear", "rough amount flexible estimate", "clarify_budget_firmness"),
    ("launch_date", "missing", "date for release", "get_firm_launch_date"),
    ("launch_date", "unclear", "launch depends on a supplier", "anchor_conditional_date"),
    ("owner", "missing", "who approves scope", "identify_single_approver"),
    ("features", "unclear", "appointment scheduling tool", "clarify_booking_mechanism"),
    ("features", "missing", "login accounts profiles", "clarify_auth_need"),
    ("features", "unclear", "conditional funding decision", "resolve_conditional_feature"),
    ("integrations", "missing", "hosting DNS domain", "confirm_domain_and_hosting"),
    ("integrations", "unclear", "CRM integration if approved", "resolve_conditional_integration"),
    ("content_assets", "missing", "vector logo photo assets", "confirm_media_assets"),
    (
        "content_assets",
        "unclear",
        "copy delivery depends on another person",
        "resolve_content_dependency",
    ),
    ("design_style", "missing", "reference sites and examples", "get_visual_references"),
    ("design_style", "unclear", "clean visual style typography", "translate_vague_style"),
    ("pages", "missing", "legal privacy policy", "confirm_utility_pages"),
    ("pages", "unclear", "contact details or form", "disambiguate_page_vs_feature"),
    ("audience", "missing", "target group readers", "identify_primary_audience"),
    ("goal", "unclear", "measure the result", "define_success_metric"),
    ("exclusions", "unclear", "work deferred to a later phase", "lock_deferred_items"),
    ("integrations", "missing", "required third party tools", "list_required_integrations"),
]


def evaluate(filtered=False, embed=None):
    retriever = HybridRRFRetriever()
    total = first = covered = incompatible = 0
    misses = []
    for field, state, query, intent in PROBES:
        kwargs = {"reason": state} if filtered else {}
        hits, _ = retriever.retrieve(
            field_id=field, query_text=query, open_fields={field}, embed_fn=embed, **kwargs
        )
        total += len(hits)
        covered += bool(hits)
        if hits and hits[0].example.intent == intent:
            first += 1
        else:
            misses.append(intent)
        incompatible += sum(state not in h.example.tags or "conflict" in h.example.tags for h in hits)
    return dict(
        probes=len(PROBES),
        covered=covered,
        correct_first=first,
        returned_examples=total,
        incompatible=incompatible,
        misses=misses,
    )


if __name__ == "__main__":
    if "reason" not in inspect.signature(HybridRRFRetriever.retrieve).parameters:
        results = {"overlap": evaluate()}
    else:
        results = {"bm25": evaluate(), "state_bm25": evaluate(True)}
        if "--semantic" in sys.argv:
            from backend.app.ml.matcher import LazyMiniLMMatcher

            model = LazyMiniLMMatcher()
            model.embed_texts(["Check local model"])
            results["state_hybrid"] = evaluate(True, model.embed_texts)
    print(json.dumps(results, indent=2))
