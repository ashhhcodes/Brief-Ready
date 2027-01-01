import { describe, expect, it } from 'vitest';
import type { ConflictRecord, ReviewResponse } from '../types/api';
import type { ApprovalRecord } from './exportBuilders';
import { buildReplyDiffSummary } from './replyDiff';

function conflict(): ConflictRecord {
  return {
    id: 'cf-launch',
    field_id: 'launch_date',
    kind: 'tentative_change',
    summary: 'R3 tentatively changes the R2 date.',
    existing_evidence_id: 'ev-r2',
    incoming_evidence_id: 'ev-r3',
    existing_quote: 'Go live on 12 May 2027',
    existing_span: { start: 0, end: 22 },
    existing_source_index: 2,
    incoming_quote: 'Maybe 17 May instead',
    incoming_span: { start: 0, end: 20 },
    incoming_source_index: 3,
    resolution_status: 'open',
    requires_human_approval: true,
  };
}

function review(overrides: Partial<ReviewResponse> = {}): ReviewResponse {
  return {
    request_id: 'req-diff',
    revision: 3,
    mode_requested: 'rules_only',
    mode_effective: 'rules_only',
    offset_unit: 'unicode_code_point',
    evidence: [],
    conflicts: [],
    dependencies: [],
    open_decisions: [],
    questions: [],
    draft_brief: [],
    checklist: [],
    ml_matches: [],
    fallbacks: {
      ml_used: false,
      ml_fallback_reason: null,
      llm_used: false,
      llm_fallback_reason: null,
      template_question_count: 0,
    },
    latency_ms: { rules: 1, ml: 0, retrieval: 0, llm: 0, total: 1 },
    ...overrides,
  };
}

const emptyApprovals: Record<string, ApprovalRecord> = {};

describe('reply change summary', () => {
  it('reports a newly opened R2/R3 conflict without treating it as approved', () => {
    const before = review({
      open_decisions: [
        {
          id: 'dec-launch',
          field_id: 'launch_date',
          reason: 'unclear',
          summary: 'Launch timing needs clarification.',
          related_evidence_ids: ['ev-r1'],
          related_conflict_id: null,
        },
      ],
      questions: [
        {
          id: 'q-date',
          field_id: 'launch_date',
          priority: 1,
          reason: 'unclear',
          question: 'What launch date should we plan around?',
          example_ids: [],
          origin: 'template',
        },
      ],
    });
    const after = review({
      conflicts: [conflict()],
      open_decisions: [
        {
          id: 'dec-conflict',
          field_id: 'launch_date',
          reason: 'conflict',
          summary: 'Resolve the date conflict.',
          related_evidence_ids: ['ev-r2', 'ev-r3'],
          related_conflict_id: 'cf-launch',
        },
      ],
      questions: [
        {
          id: 'q-conflict',
          field_id: 'launch_date',
          priority: 1,
          reason: 'conflict',
          question: 'Which launch date should we keep?',
          example_ids: [],
          origin: 'template',
        },
      ],
      checklist: [
        {
          id: 'task-launch-date',
          field_id: 'launch_date',
          title: 'Plan launch milestone: 12 May 2027',
          status: 'suspended',
          evidence_ids: ['ev-r2', 'ev-r3'],
          source_index: 2,
          approved_by_human: false,
        },
      ],
    });

    const summary = buildReplyDiffSummary('added', before, after, emptyApprovals, emptyApprovals);
    expect(summary.conflictsOpened).toEqual({ count: 1, fields: ['Launch Date'] });
    expect(summary.openRemaining).toBe(1);
    expect(JSON.stringify(summary)).not.toMatch(/auto-approved/i);
  });

  it('reports R4 clearing the conflict and the grounded date awaiting explicit review', () => {
    const before = review({
      conflicts: [conflict()],
      open_decisions: [
        {
          id: 'dec-conflict',
          field_id: 'launch_date',
          reason: 'conflict',
          summary: 'Confirm the date.',
          related_evidence_ids: ['ev-r2', 'ev-r3'],
          related_conflict_id: 'cf-launch',
        },
      ],
      questions: [
        {
          id: 'q-date',
          field_id: 'launch_date',
          priority: 1,
          reason: 'conflict',
          question: 'Which date is final?',
          example_ids: [],
          origin: 'template',
        },
      ],
    });
    const after = review({
      revision: 4,
      evidence: [
        {
          id: 'ev-r4',
          field_id: 'launch_date',
          status: 'confirmed',
          value: '17 May 2027',
          quote: 'Final date is 17 May 2027',
          span: { start: 0, end: 26 },
          source_index: 4,
          source_label: 'R4',
          has_negation: false,
          has_condition: false,
          qualifier: null,
          confidence: 1,
          origin: 'rules',
          needs_review: false,
        },
      ],
      checklist: [
        {
          id: 'task-launch-date',
          field_id: 'launch_date',
          title: 'Plan launch milestone: 17 May 2027',
          status: 'proposed',
          evidence_ids: ['ev-r4'],
          source_index: 4,
          approved_by_human: false,
        },
      ],
    });

    const summary = buildReplyDiffSummary('added', before, after, emptyApprovals, emptyApprovals);
    expect(summary.conflictsCleared).toEqual({ count: 1, fields: ['Launch Date'] });
    expect(summary.resolvedFields).toEqual(['Launch Date']);
    expect(summary.closedQuestions).toEqual(['Which date is final?']);
    expect(summary.awaitingConfirmation).toBe(1);
  });

  it.each(['edited', 'deleted'] as const)('reports approvals reopened after a reply is %s', (action) => {
    const approved: Record<string, ApprovalRecord> = {
      'task-launch-date': {
        itemId: 'task-launch-date',
        fieldId: 'launch_date',
        sourceIndex: 4,
        evidenceIds: ['ev-r4'],
        approvedAtRevision: 4,
        text: 'Plan launch milestone: 17 May 2027',
        humanConfirmed: true,
      },
    };
    const summary = buildReplyDiffSummary(action, review(), review(), approved, emptyApprovals);
    expect(summary.reopenedApprovals).toEqual({ count: 1, fields: ['Launch Date'] });
  });

  it('reports zero changes while retaining the open-decision count', () => {
    const open = review({
      open_decisions: [
        {
          id: 'dec-budget',
          field_id: 'budget',
          reason: 'missing',
          summary: 'Budget is missing.',
          related_evidence_ids: [],
          related_conflict_id: null,
        },
      ],
    });
    const summary = buildReplyDiffSummary('added', open, open, emptyApprovals, emptyApprovals);
    expect(summary.closedQuestions).toEqual([]);
    expect(summary.resolvedFields).toEqual([]);
    expect(summary.conflictsOpened.count).toBe(0);
    expect(summary.conflictsCleared.count).toBe(0);
    expect(summary.reopenedApprovals.count).toBe(0);
    expect(summary.awaitingConfirmation).toBe(0);
    expect(summary.openRemaining).toBe(1);
  });
});
