"""Configuration, constants, and canonical brief-field metadata for BriefReady."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Dict, List

APP_VERSION = "0.2.0"
# Lightweight deployments run the same deterministic checks without local inference.
RULES_ONLY = os.getenv("BRIEFREADY_RULES_ONLY", "0") == "1"
OFFSET_UNIT = "unicode_code_point"

REPO_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = REPO_ROOT / "data"
TEMPLATES_PATH = DATA_DIR / "templates.json"
QUESTION_EXAMPLES_PATH = DATA_DIR / "question_examples.json"

# Layer B thresholds frozen after 15 dev cases. Override only for experiments.
MIN_MATCH_SCORE = float(os.getenv("BRIEFREADY_MIN_MATCH_SCORE", "0.45"))
MIN_MATCH_MARGIN = float(os.getenv("BRIEFREADY_MIN_MATCH_MARGIN", "0.06"))
RRF_K = 60
TOP_K_EXAMPLES = 3
MAX_QUESTIONS = 5

# Optional local ML / Ollama settings (127.0.0.1 only for privacy)
EMBEDDING_REVISION = "1110a243fdf4706b3f48f1d95db1a4f5529b4d41"
EMBEDDING_MODEL_NAME = os.getenv("BRIEFREADY_EMBEDDING_MODEL", "all-MiniLM-L6-v2")
OLLAMA_BASE_URL = os.getenv("BRIEFREADY_OLLAMA_URL", "http://127.0.0.1:11434")
OLLAMA_MODEL = os.getenv("BRIEFREADY_OLLAMA_MODEL", "qwen2.5:1.5b-instruct")
OLLAMA_TIMEOUT_SECONDS = float(os.getenv("BRIEFREADY_OLLAMA_TIMEOUT", "5.0"))
OLLAMA_HEALTH_TIMEOUT_SECONDS = 0.5

# CORS origins for local Vite dev server and optional hosted frontend via env var
_DEFAULT_CORS_ORIGINS: List[str] = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
    "http://localhost:4173",
    "http://127.0.0.1:4173",
]


def _parse_allowed_cors_origins(raw: str | None) -> List[str]:
    if not raw:
        return list(_DEFAULT_CORS_ORIGINS)
    parsed = [
        origin.strip().rstrip("/")
        for origin in raw.split(",")
        if origin.strip() and origin.strip().rstrip("/") != "*"
    ]
    return parsed if parsed else list(_DEFAULT_CORS_ORIGINS)


ALLOWED_CORS_ORIGINS: List[str] = _parse_allowed_cors_origins(
    os.getenv("BRIEFREADY_ALLOWED_ORIGINS")
)

# Canonical brief fields in display order
CANONICAL_FIELDS: List[str] = [
    "pages",
    "features",
    "exclusions",
    "launch_date",
    "owner",
    "budget",
    "goal",
    "audience",
    "design_style",
    "content_assets",
    "integrations",
]

FIELD_LABELS: Dict[str, str] = {
    "acceptance_criteria": "Definition of done",
    "manual_review": "Unmapped statements",
    "pages": "Pages & Sitemap",
    "features": "Functional Features",
    "exclusions": "Exclusions / Out of Scope",
    "launch_date": "Launch Date",
    "owner": "Decision & Content Owner",
    "budget": "Budget",
    "goal": "Goal & Success Criteria",
    "audience": "Target Audience",
    "design_style": "Design & Brand Style",
    "content_assets": "Copy & Media Assets",
    "integrations": "Integrations & Hosting",
}

# Lower number = higher priority when selecting top <= 5 clarification questions
FIELD_PRIORITY: Dict[str, int] = {
    "launch_date": 1,
    "owner": 2,
    "pages": 3,
    "budget": 4,
    "features": 5,
    "exclusions": 6,
    "goal": 7,
    "audience": 8,
    "content_assets": 9,
    "integrations": 10,
    "design_style": 11,
}

# Short prototype descriptions for Layer B MiniLM paraphrase-to-field matching
FIELD_PROTOTYPES: Dict[str, str] = {
    "pages": "Website pages, sitemap, navigation menu, Home, About, Contact, Services, FAQ, Gallery, Pricing pages",
    "features": "Interactive functionality such as booking portal, appointment scheduling, search, login, user accounts, contact form, live chat",
    "exclusions": "Out of scope items explicitly excluded, omitted, skipped, avoided, or not wanted in this release",
    "launch_date": "Target launch date, go live deadline, release schedule, milestone date",
    "owner": "Person responsible for approvals, final sign-off, publication approval, content owner, decision maker",
    "budget": "Project budget, spend ceiling, cost limit, maximum price, dollar amount, financial cap",
    "goal": "Primary business goal, website purpose, success metric, lead generation, growing the business, building trust",
    "audience": "Target audience, intended visitors, customers, readers, people who will read or use the website",
    "design_style": "Visual design direction, brand look and feel, colors, typography, modern, clean, minimal, inviting",
    "content_assets": "Copywriting, text, photos, photography, headshots, images, logo files, brand kit delivered",
    "integrations": "Third-party tools and hosting, analytics, GA4, Mailchimp, CRM, payments, domain, DNS setup",
}
