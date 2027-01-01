"""Unit tests for BRIEFREADY_ALLOWED_ORIGINS CORS configuration."""

from __future__ import annotations

import importlib

from backend.app import config

EXPECTED_DEFAULTS = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
    "http://localhost:4173",
    "http://127.0.0.1:4173",
]


def test_cors_origins_default_when_unset_or_empty(monkeypatch) -> None:
    monkeypatch.delenv("BRIEFREADY_ALLOWED_ORIGINS", raising=False)
    importlib.reload(config)
    assert config.ALLOWED_CORS_ORIGINS == EXPECTED_DEFAULTS

    monkeypatch.setenv("BRIEFREADY_ALLOWED_ORIGINS", "   , ,  ")
    importlib.reload(config)
    assert config.ALLOWED_CORS_ORIGINS == EXPECTED_DEFAULTS


def test_cors_origins_parses_comma_separated_https_with_whitespace_and_slashes(
    monkeypatch,
) -> None:
    monkeypatch.setenv(
        "BRIEFREADY_ALLOWED_ORIGINS",
        " https://briefready.vercel.app/ , , https://preview-123.vercel.app/// , * ",
    )
    importlib.reload(config)
    assert config.ALLOWED_CORS_ORIGINS == [
        "https://briefready.vercel.app",
        "https://preview-123.vercel.app",
    ]
    assert "*" not in config.ALLOWED_CORS_ORIGINS

    # Restore clean default state for subsequent tests
    monkeypatch.delenv("BRIEFREADY_ALLOWED_ORIGINS", raising=False)
    importlib.reload(config)
