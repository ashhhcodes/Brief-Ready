/** Strict TypeScript mirror of backend/app/schemas.py & docs/API_CONTRACT.md. */

export type ModeType = 'rules_only' | 'rules_ml' | 'full';
export type EvidenceStatus = 'confirmed' | 'excluded' | 'unclear' | 'missing';
export type EvidenceOrigin = 'rules' | 'ml' | 'human';
export type QualifierType = 'negation' | 'condition' | 'uncertainty' | 'vague';
export type ConflictKind = 'tentative_change' | 'direct_contradiction' | 'scope_reversal';
export type TaskStatus = 'proposed' | 'suspended' | 'excluded';
export type QuestionReason = 'conflict' | 'unclear' | 'missing' | 'manual_review';
export type FindingSeverity = 'block' | 'warn';
export type QuestionOrigin = 'template' | 'ollama' | 'neutral_fallback';

export interface Span {
  start: number;
  end: number;
}

export interface ReplyInput {
  label: string;
  text: string;
}

export interface EvidenceRecord {
  id: string;
  field_id: string;
  status: EvidenceStatus;
  value: string | null;
  quote: string | null;
  span: Span | null;
  source_index: number | null;
  source_label: string | null;
  has_negation: boolean;
  has_condition: boolean;
  qualifier: QualifierType | null;
  confidence: number;
  origin: EvidenceOrigin;
  needs_review: boolean;
}

export interface ConflictRecord {
  id: string;
  field_id: string;
  kind: ConflictKind;
  summary: string;
  existing_evidence_id: string;
  incoming_evidence_id: string;
  existing_quote: string;
  existing_span: Span;
  existing_source_index: number;
  incoming_quote: string;
  incoming_span: Span;
  incoming_source_index: number;
  resolution_status: 'open' | 'resolved';
  requires_human_approval: boolean;
}

export interface DependencyLink {
  source_index: number;
  field_id: string;
  affected_task_ids: string[];
  reason: string;
}

export interface OpenDecision {
  id: string;
  field_id: string;
  reason: QuestionReason;
  summary: string;
  related_evidence_ids: string[];
  related_conflict_id: string | null;
}

export interface QuestionItem {
  id: string;
  field_id: string;
  priority: number;
  reason: QuestionReason;
  question: string;
  example_ids: string[];
  origin: QuestionOrigin;
}

export interface DraftBriefItem {
  field_id: string;
  label: string;
  status: EvidenceStatus;
  text: string;
  evidence_ids: string[];
}

export interface ChecklistItem {
  id: string;
  field_id: string;
  title: string;
  status: TaskStatus;
  evidence_ids: string[];
  source_index: number;
  approved_by_human: boolean;
}

export interface MLMatchCandidate {
  field_id: string;
  score: number;
}

export interface MLMatchRecord {
  quote: string;
  span: Span;
  source_index: number;
  top_field_id: string | null;
  top_score: number;
  second_field_id: string | null;
  second_score: number;
  margin: number;
  accepted: boolean;
  needs_review: boolean;
  candidates: MLMatchCandidate[];
}

export interface FallbackFlags {
  ml_used: boolean;
  ml_fallback_reason: string | null;
  llm_used: boolean;
  llm_fallback_reason: string | null;
  template_question_count: number;
}

export interface LatencyMetrics {
  rules: number;
  ml: number;
  retrieval: number;
  llm: number;
  total: number;
}

export interface HealthResponse {
  status: 'ok';
  rules_ready: boolean;
  ml_loaded: boolean;
  ml_available: boolean;
  ollama_reachable: boolean;
  ollama_model: string;
  offset_unit: string;
  version: string;
}

export interface ReviewRequest {
  request_id: string;
  revision: number;
  original_text: string;
  replies: ReplyInput[];
  mode: ModeType;
}

export interface ReviewResponse {
  request_id: string;
  revision: number;
  mode_requested: ModeType;
  mode_effective: ModeType;
  offset_unit: string;
  evidence: EvidenceRecord[];
  conflicts: ConflictRecord[];
  dependencies: DependencyLink[];
  open_decisions: OpenDecision[];
  questions: QuestionItem[];
  draft_brief: DraftBriefItem[];
  checklist: ChecklistItem[];
  ml_matches: MLMatchRecord[];
  fallbacks: FallbackFlags;
  latency_ms: LatencyMetrics;
}

export interface CheckItem {
  id: string;
  field_id: string;
  text: string;
  evidence_ids: string[];
  cited_revision: number;
  human_approved: boolean;
}

export interface CheckRequest {
  request_id: string;
  revision: number;
  latest_revision: number;
  original_text: string;
  replies: ReplyInput[];
  evidence: EvidenceRecord[];
  conflicts: ConflictRecord[];
  items: CheckItem[];
}

export interface CheckFinding {
  item_id: string | null;
  severity: FindingSeverity;
  code: string;
  message: string;
  field_id: string | null;
  evidence_id: string | null;
}

export interface SpanCheck {
  evidence_id: string;
  valid: boolean;
  reason: string | null;
}

export interface CheckResponse {
  request_id: string;
  revision: number;
  latest_revision: number;
  offset_unit: string;
  passed: boolean;
  blocked_count: number;
  warning_count: number;
  findings: CheckFinding[];
  span_checks: SpanCheck[];
  latency_ms: number;
}

export interface ValidationDetail {
  loc: Array<string | number>;
  msg: string;
  type: string;
}

export const FIELD_LABELS: Record<string, string> = {
  pages: 'Pages & Sitemap',
  features: 'Functional Features',
  exclusions: 'Exclusions / Out of Scope',
  launch_date: 'Launch Date',
  owner: 'Decision & Content Owner',
  budget: 'Budget',
  goal: 'Goal & Success Criteria',
  acceptance_criteria: 'Definition of done',
  audience: 'Target Audience',
  design_style: 'Design & Brand Style',
  content_assets: 'Copy & Media Assets',
  integrations: 'Integrations & Hosting',
};
