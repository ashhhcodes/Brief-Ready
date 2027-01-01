import { describe, expect, it } from 'vitest';
import type { ReviewResponse } from '../types/api';
import type { ApprovalRecord, ProposedItem } from './exportBuilders';
import { selectReadinessCounts } from './readiness';

function makeReview(overrides: Partial<ReviewResponse> = {}): ReviewResponse {
  return {
    request_id: 'readiness', revision: 2, mode_requested: 'rules_only', mode_effective: 'rules_only', offset_unit: 'unicode_code_point',
    evidence: [{ id: 'ev-pages', field_id: 'pages', status: 'confirmed', value: 'Home', quote: 'Home', span: { start: 0, end: 4 }, source_index: 0, source_label: 'Original', has_negation: false, has_condition: false, qualifier: null, confidence: 1, origin: 'rules', needs_review: false }],
    conflicts: [], dependencies: [], open_decisions: [], questions: [],
    draft_brief: [{ field_id: 'features', label: 'Functional Features', status: 'missing', text: 'To be confirmed', evidence_ids: [] }],
    checklist: [{ id: 'task-pages', field_id: 'pages', title: 'Build Home', status: 'proposed', evidence_ids: ['ev-pages'], source_index: 0, approved_by_human: false }],
    ml_matches: [], fallbacks: { ml_used: false, ml_fallback_reason: null, llm_used: false, llm_fallback_reason: null, template_question_count: 0 }, latency_ms: { rules: 1, ml: 0, retrieval: 0, llm: 0, total: 1 },
    ...overrides,
  };
}

describe('readiness selector', () => {
  it('counts approvals, pending grounded work, conflicts, missing fields, and blocked proposals separately', () => {
    const approved: ApprovalRecord = { itemId: 'task-pages', fieldId: 'pages', sourceIndex: 0, evidenceIds: ['ev-pages'], approvedAtRevision: 2, text: 'Build Home', humanConfirmed: true };
    const blocked: ProposedItem = { id: 'prop-1', fieldId: 'features', text: 'Add checkout', evidenceIds: [], citedRevision: 2, createdAt: 0, validationState: 'blocked', findings: [] };
    expect(selectReadinessCounts(makeReview(), { [approved.itemId]: approved }, [blocked])).toEqual({ confirmed: 1, awaitingReview: 0, conflicts: 0, missingTbc: 1, blockedProposed: 1 });
  });
  it('does not count suspended checklist tasks as awaiting review', () => {
    const review = makeReview({ conflicts: [{ id: 'cf', field_id: 'pages', kind: 'direct_contradiction', summary: 'Conflict', existing_evidence_id: 'a', incoming_evidence_id: 'b', existing_quote: 'Home', existing_span: { start: 0, end: 4 }, existing_source_index: 0, incoming_quote: 'Menu', incoming_span: { start: 0, end: 4 }, incoming_source_index: 1, resolution_status: 'open', requires_human_approval: true }], checklist: [{ id: 'task-pages', field_id: 'pages', title: 'Build Home', status: 'suspended', evidence_ids: ['ev-pages'], source_index: 0, approved_by_human: false }] });
    expect(selectReadinessCounts(review, {}, []).awaitingReview).toBe(0);
    expect(selectReadinessCounts(review, {}, []).conflicts).toBe(1);
  });
});
