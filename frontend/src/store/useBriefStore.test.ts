import { beforeEach, describe, expect, it, vi } from 'vitest';
import type { CheckResponse, ReviewResponse } from '../types/api';
import {
  buildApprovedBriefText,
  buildOpenQuestionsText,
  evaluateApprovalCheck,
  isApprovalExportEligible,
  type ApprovalRecord,
  type ProposedItem,
} from '../utils/exportBuilders';
import { isResponseFresh, pruneAffectedApprovals, useBriefStore } from './useBriefStore';
import { createDraftSnapshot } from '../utils/draftStorage';

function makeReview(overrides: Partial<ReviewResponse> = {}): ReviewResponse {
  return {
    request_id: 'rev-1',
    revision: 2,
    mode_requested: 'rules_only',
    mode_effective: 'rules_only',
    offset_unit: 'unicode_code_point',
    evidence: [
      {
        id: 'ev-pages',
        field_id: 'pages',
        status: 'confirmed',
        value: 'Home, Contact',
        quote: 'Home and Contact',
        span: { start: 29, end: 45 },
        source_index: 0,
        source_label: 'Original',
        has_negation: false,
        has_condition: false,
        qualifier: null,
        confidence: 1.0,
        origin: 'rules',
        needs_review: false,
      },
      {
        id: 'ev-excl',
        field_id: 'exclusions',
        status: 'excluded',
        value: 'online payments',
        quote: 'No online payments',
        span: { start: 96, end: 114 },
        source_index: 0,
        source_label: 'Original',
        has_negation: true,
        has_condition: false,
        qualifier: 'negation',
        confidence: 1.0,
        origin: 'rules',
        needs_review: false,
      },
    ],
    conflicts: [],
    dependencies: [],
    open_decisions: [
      {
        id: 'dec-1',
        field_id: 'launch_date',
        reason: 'missing',
        summary: 'Launch date missing',
        related_evidence_ids: [],
        related_conflict_id: null,
      },
    ],
    questions: [
      {
        id: 'q-001',
        field_id: 'launch_date',
        priority: 1,
        reason: 'missing',
        question: 'What target launch date are you aiming for?',
        example_ids: [],
        origin: 'template',
      },
    ],
    draft_brief: [
      {
        field_id: 'pages',
        label: 'Pages & Sitemap',
        status: 'confirmed',
        text: 'Home, Contact',
        evidence_ids: ['ev-pages'],
      },
      {
        field_id: 'launch_date',
        label: 'Launch Date',
        status: 'missing',
        text: 'To be confirmed',
        evidence_ids: [],
      },
    ],
    checklist: [
      {
        id: 'task-pages',
        field_id: 'pages',
        title: 'Review and structure pages: Home, Contact',
        status: 'proposed',
        evidence_ids: ['ev-pages'],
        source_index: 0,
        approved_by_human: false,
      },
    ],
    ml_matches: [],
    fallbacks: {
      ml_used: false,
      ml_fallback_reason: null,
      llm_used: false,
      llm_fallback_reason: null,
      template_question_count: 1,
    },
    latency_ms: { rules: 1.1, ml: 0, retrieval: 0, llm: 0, total: 1.2 },
    ...overrides,
  };
}

describe('stale response & approval safety', () => {
  beforeEach(() => {
    useBriefStore.getState().resetSession();
    vi.restoreAllMocks();
  });

  it('drops stale request_id or revision responses', () => {
    expect(isResponseFresh({ request_id: 'req-2', revision: 5 }, 'req-2', 5)).toBe(true);
    expect(isResponseFresh({ request_id: 'req-1', revision: 5 }, 'req-2', 5)).toBe(false);
    expect(isResponseFresh({ request_id: 'req-2', revision: 4 }, 'req-2', 5)).toBe(false);

    useBriefStore.setState({ requestId: 'req-live', revision: 3 });
    const acceptedStaleRev = useBriefStore.getState().applyReviewResponse(
      makeReview({ request_id: 'req-live', revision: 2 })
    );
    const acceptedStaleId = useBriefStore.getState().applyReviewResponse(
      makeReview({ request_id: 'req-old', revision: 3 })
    );
    expect(acceptedStaleRev).toBe(false);
    expect(acceptedStaleId).toBe(false);
    expect(useBriefStore.getState().reviewResult).toBeNull();
  });

  it('reopens only affected approvals when a reply changes or conflict opens', () => {
    const approvals: Record<string, ApprovalRecord> = {
      'task-pages': {
        itemId: 'task-pages',
        fieldId: 'pages',
        sourceIndex: 0,
        evidenceIds: ['ev-pages'],
        approvedAtRevision: 1,
        text: 'Pages: Home, Contact',
        humanConfirmed: true,
      },
      'task-launch-date': {
        itemId: 'task-launch-date',
        fieldId: 'launch_date',
        sourceIndex: 2,
        evidenceIds: ['ev-date'],
        approvedAtRevision: 1,
        text: 'Launch: 12 May 2027',
        humanConfirmed: true,
      },
    };

    const review = makeReview({
      revision: 2,
      conflicts: [
        {
          id: 'cf-1',
          field_id: 'launch_date',
          kind: 'tentative_change',
          summary: 'Tentative reply',
          existing_evidence_id: 'ev-date',
          incoming_evidence_id: 'ev-date-2',
          existing_quote: '12 May 2027',
          existing_span: { start: 0, end: 11 },
          existing_source_index: 2,
          incoming_quote: 'Maybe 17 May',
          incoming_span: { start: 0, end: 12 },
          incoming_source_index: 3,
          resolution_status: 'open',
          requires_human_approval: true,
        },
      ],
    });

    const next = pruneAffectedApprovals(approvals, review, [3]);
    expect(next['task-pages']).toBeDefined();
    expect(next['task-pages'].approvedAtRevision).toBe(2);
    expect(next['task-launch-date']).toBeUndefined();
  });

  it('keeps unsupported edit in Proposed and excludes it from Approved Brief output', () => {
    const blockedProposed: ProposedItem = {
      id: 'prop-1',
      fieldId: 'pages',
      text: 'Build a contact form',
      evidenceIds: ['ev-pages'],
      citedRevision: 2,
      createdAt: 0,
      validationState: 'blocked',
      findings: [
        {
          item_id: 'prop-1',
          severity: 'block',
          code: 'UNAPPROVED_SCOPE_ADDITION',
          message: 'Contact only names a page.',
          field_id: 'pages',
          evidence_id: 'ev-pages',
        },
      ],
    };

    const proposedById = new Map([[blockedProposed.id, blockedProposed]]);
    const candidateApproval: ApprovalRecord = {
      itemId: 'prop-1',
      fieldId: 'pages',
      sourceIndex: null,
      evidenceIds: ['ev-pages'],
      approvedAtRevision: 2,
      text: 'Build a contact form',
      humanConfirmed: true,
    };

    // Even if someone tried to force it in, export eligibility blocks it!
    expect(
      isApprovalExportEligible(candidateApproval, 2, new Set(), proposedById, new Set(['ev-excl']))
    ).toBe(false);

    const validApproval: ApprovalRecord = {
      itemId: 'task-pages',
      fieldId: 'pages',
      sourceIndex: 0,
      evidenceIds: ['ev-pages'],
      approvedAtRevision: 2,
      text: 'Pages: Home, Contact',
      humanConfirmed: true,
    };

    const briefText = buildApprovedBriefText({
      approvedItems: [validApproval],
      exclusions: [makeReview().evidence[1]],
      pendingBrief: [makeReview().draft_brief[1]],
      openConflicts: [],
      questions: makeReview().questions,
    });

    expect(briefText).toContain('Pages: Home, Contact');
    expect(briefText).not.toContain('Build a contact form');
    expect(briefText).toContain('Explicit Exclusions (Out of Scope):');
    expect(briefText).toContain('No online payments');
    expect(briefText).toContain('To be confirmed');
  });

  it('builds Approved Brief and Open Questions separately', () => {
    const review = makeReview();
    const briefText = buildApprovedBriefText({
      approvedItems: [],
      exclusions: [review.evidence[1]],
      pendingBrief: [review.draft_brief[1]],
      openConflicts: [],
      questions: review.questions,
    });
    const questionsText = buildOpenQuestionsText(review.questions);

    expect(briefText).not.toContain('Hi — a few quick questions');
    expect(questionsText).toContain('What target launch date are you aiming for?');
    expect(questionsText).not.toContain('Explicit Exclusions');
    expect(questionsText).not.toContain('No online payments');
    expect(questionsText).not.toContain('Build a contact form');
    expect(questionsText).not.toMatch(/\b(?:proposed|excluded)\b/i);
  });

  it('clears the reply audit summary when loading a new brief or resetting the session', () => {
    const summary = {
      action: 'added' as const,
      closedQuestions: [],
      resolvedFields: [],
      conflictsOpened: { count: 0, fields: [] },
      conflictsCleared: { count: 0, fields: [] },
      reopenedApprovals: { count: 0, fields: [] },
      awaitingConfirmation: 0,
      openRemaining: 0,
    };
    useBriefStore.setState({ lastReplySummary: summary });
    useBriefStore.getState().loadExample('Build Home and Contact.', []);
    expect(useBriefStore.getState().lastReplySummary).toBeNull();

    useBriefStore.setState({ lastReplySummary: summary });
    useBriefStore.getState().resetSession();
    expect(useBriefStore.getState().lastReplySummary).toBeNull();
  });

  it('refuses silent auto-approval when /check returns NEEDS_HUMAN_APPROVAL', async () => {
    const checkResp: CheckResponse = {
      request_id: 'apr-1',
      revision: 2,
      latest_revision: 2,
      offset_unit: 'unicode_code_point',
      passed: true,
      blocked_count: 0,
      warning_count: 1,
      findings: [
        {
          item_id: 'task-pages',
          severity: 'warn',
          code: 'NEEDS_HUMAN_APPROVAL',
          message: 'Awaiting explicit human reviewer approval.',
          field_id: 'pages',
          evidence_id: 'ev-pages',
        },
      ],
      span_checks: [{ evidence_id: 'ev-pages', valid: true, reason: null }],
      latency_ms: 0.3,
    };

    const evalRes = evaluateApprovalCheck(checkResp.findings, 'task-pages');
    expect(evalRes.hasBlock).toBe(false);
    expect(evalRes.requiresExplicitConfirmation).toBe(true);

    // End-to-end store check: requestApproveItem must pause at pendingApprovalPrompt
    useBriefStore.setState({
      revision: 2,
      originalText: 'Build a two-page website with Home and Contact.',
      reviewResult: makeReview(),
    });

    vi.stubGlobal(
      'fetch',
      vi.fn(async (_url: string, init?: RequestInit) => {
        const body = JSON.parse(String(init?.body ?? '{}'));
        return {
          ok: true,
          json: async () => ({
            ...checkResp,
            request_id: body.request_id,
            revision: body.revision,
          }),
        } as Response;
      })
    );

    const outcome = await useBriefStore.getState().requestApproveItem({
      itemId: 'task-pages',
      fieldId: 'pages',
      text: 'Review and structure pages: Home, Contact',
      evidenceIds: ['ev-pages'],
      sourceIndex: 0,
    });

    expect(outcome.status).toBe('needs_confirmation');
    expect(useBriefStore.getState().approvals['task-pages']).toBeUndefined();
    expect(useBriefStore.getState().pendingApprovalPrompt?.itemId).toBe('task-pages');

    // Only after explicit human confirmation does it become approved
    useBriefStore.getState().confirmPendingApproval();
    expect(useBriefStore.getState().approvals['task-pages']?.humanConfirmed).toBe(true);
  });

  it('freshly reviews a loaded draft and never trusts saved approval snapshots', async () => {
    vi.stubGlobal('fetch', vi.fn(async (_url: string, init?: RequestInit) => {
      const body = JSON.parse(String(init?.body ?? '{}'));
      return { ok: true, json: async () => ({ ...makeReview(), request_id: body.request_id, revision: body.revision }) } as Response;
    }));
    const draft = createDraftSnapshot({
      originalBrief: 'Build a two-page website with Home and Contact.',
      replies: [],
      manualEdits: { __approved_brief__: 'untrusted edited brief' },
      proposedItems: [],
      approvals: [{ itemId: 'task-pages', fieldId: 'pages', sourceIndex: 0, evidenceIds: ['ev-pages'], approvedAtRevision: 2, text: 'Build Home and Contact', humanConfirmed: true }],
    });
    await useBriefStore.getState().restoreDraft(draft);
    const state = useBriefStore.getState();
    expect(state.reviewResult?.request_id).toBe(state.requestId);
    expect(state.stage).toBe(2);
    expect(state.approvals).toEqual({});
    expect(state.manualEdits).toEqual({});
    expect(state.draftNotice).toMatch(/not trusted or restored/i);
    vi.unstubAllGlobals();
  });
});
