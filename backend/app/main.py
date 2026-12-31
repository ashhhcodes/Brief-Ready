"""FastAPI entry point for BriefReady.

Privacy guarantees:
- Stateless: no database, no disk persistence of client messages.
- Non-logging middleware: logs method, path, status, and duration ONLY.
- Never logs raw request bodies, query params, or client text.
"""

from __future__ import annotations

import logging
import time
from typing import Callable

from fastapi import FastAPI, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from .config import ALLOWED_CORS_ORIGINS, APP_VERSION, OLLAMA_MODEL
from .engine.pipeline import check_ollama_health, get_ml_status, run_review
from .engine.verifier import run_check
from .schemas import CheckRequest, CheckResponse, HealthResponse, ReviewRequest, ReviewResponse

logger = logging.getLogger("briefready.api")

app = FastAPI(
    title="BriefReady API",
    version=APP_VERSION,
    description="Stateless, evidence-backed website brief reviewer (Layer A rules + optional Layer B ML/RAG).",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_CORS_ORIGINS,
    allow_credentials=False,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["Content-Type", "X-Request-Id"],
)


@app.middleware("http")
async def privacy_safe_metadata_logger(request: Request, call_next: Callable) -> Response:
    """Log ONLY HTTP metadata (method, path, status, latency_ms) — never request bodies."""
    t0 = time.perf_counter()
    response = await call_next(request)
    duration_ms = round((time.perf_counter() - t0) * 1000, 2)
    logger.info(
        "http_request method=%s path=%s status=%s duration_ms=%s",
        request.method,
        request.url.path,
        response.status_code,
        duration_ms,
    )
    return response


@app.exception_handler(RequestValidationError)
async def sanitized_validation_error_handler(
    _request: Request, exc: RequestValidationError
) -> JSONResponse:
    """Strip raw 'input' values from 422 responses so client text is never echoed back/logged."""
    sanitized_errors = []
    for err in exc.errors():
        sanitized_errors.append(
            {
                "loc": list(err.get("loc", ())),
                "msg": str(err.get("msg", "Invalid input")),
                "type": str(err.get("type", "validation_error")),
            }
        )
    return JSONResponse(status_code=422, content={"detail": sanitized_errors})


@app.get("/health", response_model=HealthResponse)
def health() -> HealthResponse:
    ml_loaded, ml_available = get_ml_status()
    return HealthResponse(
        status="ok",
        rules_ready=True,
        ml_loaded=ml_loaded,
        ml_available=ml_available,
        ollama_reachable=check_ollama_health(),
        ollama_model=OLLAMA_MODEL,
        version=APP_VERSION,
    )


@app.post("/review", response_model=ReviewResponse)
def review(payload: ReviewRequest) -> ReviewResponse:
    return run_review(payload)


@app.post("/check", response_model=CheckResponse)
def check(payload: CheckRequest) -> CheckResponse:
    return run_check(payload)
