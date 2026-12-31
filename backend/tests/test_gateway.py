"""Approval binding, recovery, model boundaries and isolated deployment."""
from types import SimpleNamespace

import numpy as np
import pytest

from backend.app.engine import pipeline
from backend.app.engine.gateway import preview, record_approval
from backend.app.ml.matcher import LazyMiniLMMatcher
from backend.app.schemas import GeneratedQuestionPayload, ReviewRequest
from eval.approval_replay import replay, snapshot


def test_replay_is_selective_and_repeatable():
    results = list(replay())
    assert results == list(replay())
    assert [len(p.checklist) for _, p in results] == [0, 2, 1, 1, 1, 2]
    assert [next(d.state for d in p.decisions if d.item_id == "task-budget")
            for _, p in results] == ["PENDING","READY","BLOCK","PENDING","BLOCK","READY"]
    assert "45,000" not in repr(results)


def test_approval_flag_cannot_replace_receipt():
    req = snapshot(1, approved=True)
    assert not preview(req).checklist
    with pytest.raises(ValueError):
        record_approval(snapshot(1), "task-pages")


def test_other_request_or_earlier_revision_cannot_reuse_receipt():
    req = snapshot(2, approved=True)
    token = record_approval(req, "task-pages")
    assert not preview(snapshot(1, approved=True),(token,)).checklist
    req.request_id = "different"
    assert not preview(req,(token,)).checklist


def test_placeholder_never_released():
    req = snapshot(1, approved=True)
    item = req.items[0]
    token = record_approval(req,item.id)
    item.text = "To be confirmed"
    assert preview(req,(token,)).decisions[0].state == "UNRESOLVED"
    with pytest.raises(ValueError):
        record_approval(req,item.id)


def test_duplicate_ids_fail_closed():
    req = snapshot(1, approved=True)
    token = record_approval(req,req.items[0].id)
    with pytest.raises(ValueError):
        preview(req,(token,token))
    req.items.append(req.items[0])
    with pytest.raises(ValueError):
        preview(req)


def test_global_stale_revision_suspends_all():
    req = snapshot(1,approved=True)
    tokens = tuple(record_approval(req,i.id) for i in req.items)
    req.latest_revision += 1
    assert all(d.state == "BLOCK" for d in preview(req,tokens).decisions)


def failure(*args, **kwargs):
    raise RuntimeError("DO-NOT-LEAK")


def wrong_draft(**kwargs):
    return GeneratedQuestionPayload(field_id="wrong",example_ids=["bad"],
                                    question="What is the budget?"),None


@pytest.mark.parametrize("stage",["matcher","retriever","generator","wrong_field"])
def test_advisory_failure_preserves_deterministic_fields(stage):
    request=ReviewRequest(request_id="r",revision=1,original_text="Build Home and Contact.",mode="full")
    baseline=pipeline.run_review(request.model_copy(update={"mode":"rules_only"}))
    matcher = LazyMiniLMMatcher(embed_fn=lambda x: np.ones((len(x),3)))
    if stage=="matcher":
        matcher.ensure_loaded=failure
    retriever = SimpleNamespace(retrieve=failure) if stage=="retriever" else None
    gen=SimpleNamespace(generate_question=wrong_draft if stage=="wrong_field" else failure)
    result=pipeline.run_review(request,matcher=matcher,retriever=retriever,generator=gen)
    for attr in ("evidence","draft_brief","checklist","dependencies","questions","conflicts","open_decisions"):
        assert getattr(result,attr)==getattr(baseline,attr)
    assert not result.fallbacks.llm_used
    assert result.fallbacks.llm_fallback_reason
    assert "DO-NOT-LEAK" not in result.model_dump_json()


def test_rules_profile_never_touches_models(monkeypatch):
    monkeypatch.setattr(pipeline,"RULES_ONLY",True)
    monkeypatch.setattr(pipeline._generator,"is_reachable",failure)
    assert not pipeline.check_ollama_health()
    assert pipeline.get_ml_status()==(False,False)
    req=ReviewRequest(request_id="r",revision=2,original_text="Add search.",mode="full")
    result=pipeline.run_review(req,matcher=object(),retriever=object(),generator=object())
    assert result.mode_requested=="full" and result.mode_effective=="rules_only"
    assert result.fallbacks.llm_fallback_reason=="disabled_by_profile"
    assert not result.fallbacks.ml_used and result.questions


def test_http_check_blocks_duplicate_edit_ids():
    from fastapi.testclient import TestClient
    from backend.app.main import app

    req = snapshot(1, approved=True)
    req.items.append(req.items[0])
    with TestClient(app) as api:
        response = api.post("/check", json=req.model_dump(mode="json"))
    assert response.status_code == 200
    assert not response.json()["passed"]
    assert response.json()["findings"][0]["code"] == "UNGROUNDED_ITEM"
