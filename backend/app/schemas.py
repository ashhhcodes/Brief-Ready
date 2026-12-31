"""Pydantic v2 API schemas with hard BriefReady product invariants enforced."""

from __future__ import annotations

from typing import Any, Dict, List, Literal, Optional, Union

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from .config import MAX_QUESTIONS, OFFSET_UNIT

ModeType = Literal["rules_only", "rules_ml", "full"]
EvidenceStatus = Literal["confirmed", "excluded", "unclear", "missing"]
EvidenceOrigin = Literal["rules", "ml", "human"]
QualifierType = Literal["negation", "condition", "uncertainty", "vague"]
ConflictKind = Literal["tentative_change", "direct_contradiction", "scope_reversal"]
TaskStatus = Literal["proposed", "suspended", "excluded"]
QuestionReason = Literal["conflict", "unclear", "missing", "manual_review"]
FindingSeverity = Literal["block", "warn"]


class Span(BaseModel):
    """Half-open Python Unicode code-point span [start, end)."""

    start: int = Field(..., ge=0)
    end: int = Field(..., gt=0)

    @model_validator(mode="after")
    def validate_order(self) -> "Span":
        if self.end <= self.start:
            raise ValueError("span.end must be strictly greater than span.start")
        return self


class ReplyInput(BaseModel):
    label: str = Field(..., min_length=1, max_length=32)
    text: str


class EvidenceRecord(BaseModel):
    """Evidence-backed field observation enforcing exact quote/span invariants."""

    id: str
    field_id: str
    status: EvidenceStatus
    value: Optional[str] = None
    quote: Optional[str] = None
    span: Optional[Span] = None
    source_index: Optional[int] = Field(default=None, ge=0)
    source_label: Optional[str] = None
    has_negation: bool = False
    has_condition: bool = False
    qualifier: Optional[QualifierType] = None
    confidence: float = Field(default=1.0, ge=0.0, le=1.0)
    origin: EvidenceOrigin = "rules"
    needs_review: bool = False

    @model_validator(mode="after")
    def enforce_evidence_invariants(self) -> "EvidenceRecord":
        if self.status == "missing":
            if self.quote is not None or self.span is not None or self.source_index is not None:
                raise ValueError(
                    "missing evidence records MUST have quote=null, span=null, and source_index=null"
                )
        else:
            if not self.quote:
                raise ValueError(
                    f"{self.status} evidence records MUST cite a non-empty exact quote"
                )
            if self.span is None:
                raise ValueError(f"{self.status} evidence records MUST include a non-null span")
            if self.source_index is None:
                raise ValueError(
                    f"{self.status} evidence records MUST include a non-null source_index"
                )
        return self


class ConflictRecord(BaseModel):
    id: str
    field_id: str
    kind: ConflictKind
    summary: str
    existing_evidence_id: str
    incoming_evidence_id: str
    existing_quote: str
    existing_span: Span
    existing_source_index: int = Field(..., ge=0)
    incoming_quote: str
    incoming_span: Span
    incoming_source_index: int = Field(..., ge=0)
    resolution_status: Literal["open", "resolved"] = "open"
    requires_human_approval: bool = True


class DependencyLink(BaseModel):
    source_index: int = Field(..., ge=0)
    field_id: str
    affected_task_ids: List[str]
    reason: str


class OpenDecision(BaseModel):
    id: str
    field_id: str
    reason: QuestionReason
    summary: str
    related_evidence_ids: List[str] = Field(default_factory=list)
    related_conflict_id: Optional[str] = None


class QuestionItem(BaseModel):
    id: str
    field_id: str
    priority: int = Field(..., ge=1)
    reason: QuestionReason
    question: str
    example_ids: List[str] = Field(default_factory=list)
    origin: Literal["template", "ollama", "neutral_fallback"] = "template"


class DraftBriefItem(BaseModel):
    field_id: str
    label: str
    status: EvidenceStatus
    text: str
    evidence_ids: List[str] = Field(default_factory=list)


class ChecklistItem(BaseModel):
    id: str
    field_id: str
    title: str
    status: TaskStatus
    evidence_ids: List[str] = Field(default_factory=list)
    source_index: int = Field(..., ge=0)
    approved_by_human: bool = False


class MLMatchCandidate(BaseModel):
    field_id: str
    score: float


class MLMatchRecord(BaseModel):
    quote: str
    span: Span
    source_index: int = Field(..., ge=0)
    top_field_id: Optional[str] = None
    top_score: float = 0.0
    second_field_id: Optional[str] = None
    second_score: float = 0.0
    margin: float = 0.0
    accepted: bool = False
    needs_review: bool = True
    candidates: List[MLMatchCandidate] = Field(default_factory=list)


class FallbackFlags(BaseModel):
    ml_used: bool = False
    ml_fallback_reason: Optional[str] = None
    llm_used: bool = False
    llm_fallback_reason: Optional[str] = None
    template_question_count: int = 0


class LatencyMetrics(BaseModel):
    rules: float = 0.0
    ml: float = 0.0
    retrieval: float = 0.0
    llm: float = 0.0
    total: float = 0.0


class HealthResponse(BaseModel):
    status: Literal["ok"] = "ok"
    rules_ready: bool = True
    ml_loaded: bool = False
    ml_available: bool = False
    ollama_reachable: bool = False
    ollama_model: str
    offset_unit: str = OFFSET_UNIT
    version: str


class ReviewRequest(BaseModel):
    request_id: str = Field(..., min_length=1, max_length=128)
    revision: int = Field(..., ge=0)
    original_text: str = Field(..., max_length=50_000)
    replies: List[Union[ReplyInput, str]] = Field(default_factory=list)
    mode: ModeType = "rules_only"

    @field_validator("replies", mode="before")
    @classmethod
    def normalize_replies(cls, value: Any) -> List[Dict[str, str]]:
        if value is None:
            return []
        if not isinstance(value, list):
            raise ValueError("replies must be a list")
        normalized: List[Dict[str, str]] = []
        for idx, item in enumerate(value, start=1):
            if isinstance(item, str):
                normalized.append({"label": f"R{idx}", "text": item})
            elif isinstance(item, dict):
                label = str(item.get("label") or f"R{idx}")
                text = str(item.get("text", ""))
                normalized.append({"label": label, "text": text})
            else:
                normalized.append({"label": f"R{idx}", "text": str(item)})
        return normalized

    def get_sources(self) -> List[tuple[int, str, str]]:
        """Return ordered (source_index, source_label, text) tuples."""
        sources: List[tuple[int, str, str]] = [(0, "Original", self.original_text)]
        for idx, reply in enumerate(self.replies, start=1):
            if isinstance(reply, ReplyInput):
                sources.append((idx, reply.label, reply.text))
            else:
                sources.append((idx, f"R{idx}", str(reply)))
        return sources


class ReviewResponse(BaseModel):
    request_id: str
    revision: int
    mode_requested: ModeType
    mode_effective: ModeType
    offset_unit: str = OFFSET_UNIT
    evidence: List[EvidenceRecord]
    conflicts: List[ConflictRecord]
    dependencies: List[DependencyLink]
    open_decisions: List[OpenDecision]
    questions: List[QuestionItem] = Field(..., max_length=MAX_QUESTIONS)
    draft_brief: List[DraftBriefItem]
    checklist: List[ChecklistItem]
    ml_matches: List[MLMatchRecord] = Field(default_factory=list)
    fallbacks: FallbackFlags
    latency_ms: LatencyMetrics


class CheckItem(BaseModel):
    id: str = Field(..., min_length=1)
    field_id: str = Field(..., min_length=1)
    text: str
    evidence_ids: List[str] = Field(default_factory=list)
    cited_revision: int = Field(..., ge=0)
    human_approved: bool = False


class CheckRequest(BaseModel):
    request_id: str = Field(..., min_length=1, max_length=128)
    revision: int = Field(..., ge=0)
    latest_revision: int = Field(..., ge=0)
    original_text: str = Field(..., max_length=50_000)
    replies: List[Union[ReplyInput, str]] = Field(default_factory=list)
    evidence: List[EvidenceRecord] = Field(default_factory=list)
    conflicts: List[ConflictRecord] = Field(default_factory=list)
    items: List[CheckItem] = Field(default_factory=list)

    @field_validator("replies", mode="before")
    @classmethod
    def normalize_replies(cls, value: Any) -> List[Dict[str, str]]:
        return ReviewRequest.normalize_replies(value)

    def get_sources(self) -> Dict[int, str]:
        sources: Dict[int, str] = {0: self.original_text}
        for idx, reply in enumerate(self.replies, start=1):
            if isinstance(reply, ReplyInput):
                sources[idx] = reply.text
            else:
                sources[idx] = str(reply)
        return sources


class CheckFinding(BaseModel):
    item_id: Optional[str] = None
    severity: FindingSeverity
    code: str
    message: str
    field_id: Optional[str] = None
    evidence_id: Optional[str] = None


class SpanCheck(BaseModel):
    evidence_id: str
    valid: bool
    reason: Optional[str] = None


class CheckResponse(BaseModel):
    request_id: str
    revision: int
    latest_revision: int
    offset_unit: str = OFFSET_UNIT
    passed: bool
    blocked_count: int = Field(..., ge=0)
    warning_count: int = Field(..., ge=0)
    findings: List[CheckFinding]
    span_checks: List[SpanCheck]
    latency_ms: float = 0.0


class GeneratedQuestionPayload(BaseModel):
    """Strict structured JSON schema required from Ollama Qwen2.5 1.5B output."""

    model_config = ConfigDict(extra="forbid")

    field_id: str = Field(..., min_length=1)
    example_ids: List[str] = Field(default_factory=list)
    question: str = Field(..., min_length=8, max_length=320)
