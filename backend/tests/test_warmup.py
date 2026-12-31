from unittest.mock import Mock

from backend.app.engine import pipeline


def test_explicit_warmup_isolated_failures(monkeypatch):
    matcher, generator = Mock(), Mock()
    monkeypatch.setattr(pipeline, "RULES_ONLY", False)
    monkeypatch.setattr(pipeline, "_matcher", matcher)
    monkeypatch.setattr(pipeline, "_generator", generator)
    matcher.embed_texts.side_effect = RuntimeError()
    generator.warmup.return_value = None
    assert pipeline.warmup_models() == (False, True)
    matcher.embed_texts.side_effect = None
    generator.warmup.return_value = "incomplete_load"
    assert pipeline.warmup_models() == (True, False)
    generator.warmup.side_effect = RuntimeError()
    assert pipeline.warmup_models() == (True, False)


def test_rules_profile_skips_explicit_warmup(monkeypatch):
    matcher, generator = Mock(), Mock()
    monkeypatch.setattr(pipeline, "RULES_ONLY", True)
    monkeypatch.setattr(pipeline, "_matcher", matcher)
    monkeypatch.setattr(pipeline, "_generator", generator)
    assert pipeline.warmup_models() == (False, False)
    matcher.embed_texts.assert_not_called()
    generator.warmup.assert_not_called()
