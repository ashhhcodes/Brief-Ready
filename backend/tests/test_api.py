"""API contract, health probe, privacy-safe logging, and out-of-order safety tests."""

from __future__ import annotations

import logging

from fastapi.testclient import TestClient

from backend.app.main import app

client = TestClient(app)


def test_health_is_non_blocking_and_reports_offset_contract() -> None:
    resp = client.get("/health")
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "ok"
    assert body["rules_ready"] is True
    assert body["offset_unit"] == "unicode_code_point"
    assert "ml_loaded" in body
    assert "ollama_reachable" in body


def test_review_echoes_request_id_and_revision_and_caps_questions() -> None:
    payload = {
        "request_id": "req-abc-42",
        "revision": 5,
        "original_text": "We want a clean modern website that helps grow the business.",
        "replies": [],
        "mode": "rules_only",
    }
    resp = client.post("/review", json=payload)
    assert resp.status_code == 200
    body = resp.json()
    assert body["request_id"] == "req-abc-42"
    assert body["revision"] == 5
    assert body["mode_requested"] == "rules_only"
    assert body["mode_effective"] == "rules_only"
    assert len(body["questions"]) <= 5
    assert body["offset_unit"] == "unicode_code_point"
    # Never auto-approve tasks
    assert all(task["approved_by_human"] is False for task in body["checklist"])


def test_questions_are_deduplicated_and_conflicts_first() -> None:
    payload = {
        "request_id": "req-prio-1",
        "revision": 3,
        "original_text": "We need Home, Menu, and Contact pages.",
        "replies": [
            {"label": "R1", "text": "Owner is Kavya."},
            {"label": "R2", "text": "Go live on 12 May 2027."},
            {"label": "R3", "text": "Maybe 17 May instead."},
        ],
        "mode": "rules_only",
    }
    resp = client.post("/review", json=payload)
    assert resp.status_code == 200
    questions = resp.json()["questions"]
    assert len(questions) <= 5
    assert len(questions) >= 1
    assert questions[0]["reason"] == "conflict"
    assert questions[0]["field_id"] == "launch_date"
    keys = [(q["field_id"], q["reason"]) for q in questions]
    assert len(keys) == len(set(keys))


def test_middleware_does_not_log_raw_client_message(caplog) -> None:
    secret_phrase = "SUPER_SECRET_CLIENT_PHRASE_XYZ987"
    with caplog.at_level(logging.INFO, logger="briefready.api"):
        resp = client.post(
            "/review",
            json={
                "request_id": "req-priv-1",
                "revision": 1,
                "original_text": f"We need Home and About. Note: {secret_phrase}.",
                "replies": [],
                "mode": "rules_only",
            },
        )
    assert resp.status_code == 200
    assert secret_phrase not in caplog.text


def test_validation_error_strips_raw_client_input() -> None:
    secret = "CONFIDENTIAL_TEXT_DO_NOT_ECHO"
    resp = client.post(
        "/review",
        json={
            "request_id": "req-bad",
            "revision": -1,
            "original_text": secret,
        },
    )
    assert resp.status_code == 422
    assert secret not in resp.text


def test_draft_brief_unresolved_fields_say_to_be_confirmed() -> None:
    resp = client.post(
        "/review",
        json={
            "request_id": "req-tbc",
            "revision": 1,
            "original_text": "We need Home, About, and Contact pages.",
            "replies": [],
            "mode": "rules_only",
        },
    )
    assert resp.status_code == 200
    brief = {item["field_id"]: item for item in resp.json()["draft_brief"]}
    assert brief["pages"]["status"] == "confirmed"
    assert brief["budget"]["status"] == "missing"
    assert brief["budget"]["text"] == "To be confirmed"
    assert brief["launch_date"]["status"] == "missing"
    assert brief["launch_date"]["text"] == "To be confirmed"
