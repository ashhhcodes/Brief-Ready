"""Guard measurement semantics without loading either evaluation split."""
import numpy as np
from backend.app.ml.generator import OllamaQuestionGenerator
from backend.app.ml.matcher import LazyMiniLMMatcher
from eval.run_eval import _evaluate_mode


def test_failed_generation_counted_without_changing_field_recall():
    cases = [dict(id="example", original_text="Owner is Renuka.",
                  expected={"confirmed_fields": ["owner"], "critical_gaps": ["pages"]})]
    matcher = LazyMiniLMMatcher(embed_fn=lambda texts: np.ones((len(texts), 4)))
    generator = OllamaQuestionGenerator(transport_fn=lambda *_: {})
    try:
        rules = _evaluate_mode(cases, "rules_only", matcher, generator)
        full = _evaluate_mode(cases, "full", matcher, generator)
    finally:
        generator.close()
    assert rules["fallback_cases"] == 0 and rules["llm_stage_ms"] is None
    assert full["fallback_cases"] == 1 and full["generated_questions"] == 0
    assert full["fallback_reasons"] == {"malformed_json": 1}
    assert full["field_recall"] == rules["field_recall"] == 1
    assert full["critical_gaps_in_top3"] == rules["critical_gaps_in_top3"] == 1
