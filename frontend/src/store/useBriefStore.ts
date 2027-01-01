import { create } from 'zustand';
import { ApiError, CONNECTION_ERROR, transient, waitForHealth, postCheck, postReview } from '../services/api';
import type {
  CheckFinding,
  CheckItem,
  CheckResponse,
  HealthResponse,
  ModeType,
  ReplyInput,
  ReviewResponse,
  Span,
} from '../types/api';
import {
  evaluateApprovalCheck,
  type ApprovalRecord,
  type ProposedItem,
} from '../utils/exportBuilders';
import { buildReplyDiffSummary, type ReplyDiffSummary } from '../utils/replyDiff';
import type { BriefReadyDraft } from '../utils/draftStorage';

export type StageId = 1 | 2 | 3 | 4;

export interface ActiveHighlight {
  sourceIndex: number;
  span: Span;
  quote: string;
  label?: string;
}

export interface ConflictResolutionChoice {
  conflictId: string;
  fieldId: string;
  choice: 'keep_existing' | 'adopt_incoming' | 'ask_client';
  note: string;
  resolvedAtRevision: number;
}

export interface PendingConfirmationPrompt {
  itemId: string;
  fieldId: string;
  text: string;
  evidenceIds: string[];
  sourceIndex: number | null;
  findings: CheckFinding[];
}

export interface BriefStoreState {
  stage: StageId;
  requestId: string;
  /** Active revision currently expected from async responses */
  revision: number;
  originalText: string;
  replies: ReplyInput[];
  mode: ModeType;
  health: HealthResponse | null;
  healthError: string | null;
  connecting: boolean;
  reviewResult: ReviewResponse | null;
  /** Tracks whether a background `full` upgrade is running */
  fullUpgradePending: boolean;
  fullUpgradeNote: string | null;
  manualEdits: Record<string, string>;
  approvals: Record<string, ApprovalRecord>;
  proposedItems: ProposedItem[];
  conflictResolutions: Record<string, ConflictResolutionChoice>;
  lastCheckResponse: CheckResponse | null;
  lastLatencyMs: number | null;
  activeHighlight: ActiveHighlight | null;
  isLoading: boolean;
  error: string | null;
  drawerOpen: boolean;
  pendingApprovalPrompt: PendingConfirmationPrompt | null;
  lastReplySummary: ReplyDiffSummary | null;
  draftNotice: string | null;

  // Actions
  setStage: (stage: StageId) => void;
  setOriginalText: (text: string) => void;
  setMode: (mode: ModeType) => void;
  setDrawerOpen: (open: boolean) => void;
  setActiveHighlight: (highlight: ActiveHighlight | null) => void;
  clearError: () => void;
  dismissApprovalPrompt: () => void;
  checkBackendHealth: () => Promise<void>;
  loadExample: (originalText: string, replies: ReplyInput[]) => void;
  restoreDraft: (draft: BriefReadyDraft) => Promise<void>;
  analyzeRequest: (opts?: { bumpRevision?: boolean; affectedSourceIndices?: number[] }) => Promise<void>;
  addReply: (text: string) => Promise<void>;
  updateReply: (index: number, text: string) => Promise<void>;
  deleteReply: (index: number) => Promise<void>;
  setManualEdit: (fieldId: string, text: string) => void;
  clearManualEdit: (fieldId: string) => void;
  addProposedItem: (fieldId: string, text: string, evidenceIds: string[]) => Promise<ProposedItem>;
  removeProposedItem: (itemId: string) => void;
  requestApproveItem: (params: {
    itemId: string;
    fieldId: string;
    text: string;
    evidenceIds: string[];
    sourceIndex: number | null;
    explicitHumanConfirm?: boolean;
  }) => Promise<{ status: 'approved' | 'needs_confirmation' | 'blocked'; findings: CheckFinding[] }>;
  confirmPendingApproval: () => void;
  revokeApproval: (itemId: string) => void;
  setConflictResolution: (
    conflictId: string,
    fieldId: string,
    choice: ConflictResolutionChoice['choice'],
    note?: string
  ) => void;
  applyReviewResponse: (resp: ReviewResponse) => boolean;
  applyFullUpgradeQuestions: (resp: ReviewResponse) => boolean;
  resetSession: () => void;
}

let idCounter = 0;
export function createRequestId(prefix = 'req'): string {
  idCounter += 1;
  return `${prefix}-${Date.now().toString(36)}-${idCounter}`;
}

/** In-flight AbortControllers (kept outside React state to avoid re-renders). */
let pendingHealth: Promise<void> | null = null;
let activeReviewAbort: AbortController | null = null;
let activeFullAbort: AbortController | null = null;

/**
 * Pure helper: reopen ONLY approvals affected by edited/deleted reply source indices,
 * open conflicts, or newly suspended tasks — never leave stale approvals eligible for export.
 */
export function pruneAffectedApprovals(
  approvals: Record<string, ApprovalRecord>,
  review: ReviewResponse,
  affectedSourceIndices: number[] = [],
  previous?: ReviewResponse
): Record<string, ApprovalRecord> {
  const affectedSet = new Set(affectedSourceIndices);
  const openConflictFields = new Set(
    review.conflicts.filter((c) => c.resolution_status === 'open').map((c) => c.field_id)
  );
  const suspendedTaskIds = new Set(
    review.checklist.filter((t) => t.status === 'suspended').map((t) => t.id)
  );
  const dependencyAffectedTaskIds = new Set(
    review.dependencies
      .filter((d) => affectedSet.has(d.source_index))
      .flatMap((d) => d.affected_task_ids)
  );
  const dependencyFields = new Set(
    review.dependencies
      .filter((d) => affectedSet.has(d.source_index))
      .map((d) => d.field_id)
  );
  const evidenceSourceMap = new Map(review.evidence.map((e) => [e.id, e.source_index]));

  const next: Record<string, ApprovalRecord> = {};
  for (const [key, approval] of Object.entries(approvals)) {
    if (previous) {
      const changed = approval.evidenceIds.some(id => {
        const old = previous.evidence.find(e => e.id === id);
        const now = review.evidence.find(e => e.id === id);
        return !old || !now || old.quote !== now.quote || old.value !== now.value ||
          old.source_index !== now.source_index || old.status !== now.status ||
          old.field_id !== now.field_id || old.span?.start !== now.span?.start ||
          old.span?.end !== now.span?.end;
      });
      const before = previous.checklist.find(item => item.id === approval.itemId);
      const after = review.checklist.find(item => item.id === approval.itemId);
      if (changed || (before && before.title !== after?.title)) continue;
    }
    const hitsAffectedSource =
      (approval.sourceIndex !== null && affectedSet.has(approval.sourceIndex)) ||
      approval.evidenceIds.some((eid) => {
        const src = evidenceSourceMap.get(eid);
        return src !== null && src !== undefined && affectedSet.has(src);
      });
    const isConflicted = openConflictFields.has(approval.fieldId);
    const isSuspended =
      suspendedTaskIds.has(approval.itemId) || dependencyAffectedTaskIds.has(approval.itemId);
    const hitsDepField = dependencyFields.has(approval.fieldId);

    if (hitsAffectedSource || isConflicted || isSuspended || hitsDepField) {
      // Reopen: drop stale approval so it cannot leak into Export
      continue;
    }
    // Keep untouched approval, pinned to current revision when unaffected
    next[key] = { ...approval, approvedAtRevision: review.revision };
  }
  return next;
}

/**
 * Pure helper: stale-response guard.
 * Accepts ONLY responses whose request_id AND revision match current active state.
 */
export function isResponseFresh(
  resp: { request_id: string; revision: number },
  expectedRequestId: string,
  expectedRevision: number
): boolean {
  return resp.request_id === expectedRequestId && resp.revision === expectedRevision;
}

export const useBriefStore = create<BriefStoreState>((set, get) => ({
  stage: 1,
  requestId: createRequestId('init'),
  revision: 0,
  originalText: '',
  replies: [],
  mode: 'rules_only',
  health: null,
  healthError: null,
  connecting: false,
  reviewResult: null,
  fullUpgradePending: false,
  fullUpgradeNote: null,
  manualEdits: {},
  approvals: {},
  proposedItems: [],
  conflictResolutions: {},
  lastCheckResponse: null,
  lastLatencyMs: null,
  activeHighlight: null,
  isLoading: false,
  error: null,
  drawerOpen: false,
  pendingApprovalPrompt: null,
  lastReplySummary: null,
  draftNotice: null,

  setStage: (stage) => set({ stage }),
  setOriginalText: (originalText) => {
    if (originalText === get().originalText) return;
    // Changed source text invalidates prior highlights, approvals and queued responses.
    activeReviewAbort?.abort();
    activeFullAbort?.abort();
    set({ originalText, requestId: createRequestId('edit'), reviewResult: null,
      isLoading: false, approvals: {}, pendingApprovalPrompt: null, activeHighlight: null,
      manualEdits: {}, proposedItems: [], fullUpgradePending: false, lastCheckResponse: null,
      lastReplySummary: null, conflictResolutions: {}, error: null });
  },
  setMode: (mode) => set({ mode }),
  setDrawerOpen: (drawerOpen) => set({ drawerOpen }),
  setActiveHighlight: (activeHighlight) => set({ activeHighlight }),
  clearError: () => set({ error: null }),
  dismissApprovalPrompt: () => set({ pendingApprovalPrompt: null }),

  checkBackendHealth: () => {
    if (pendingHealth) return pendingHealth;
    set({ connecting: true, healthError: null, health: null });
    pendingHealth = waitForHealth()
      .then(health => set(s => ({
        health, healthError: null,
        error: s.error === CONNECTION_ERROR ? null : s.error,
      })))
      .catch(() => set({ health: null, healthError: CONNECTION_ERROR }))
      .finally(() => {
        pendingHealth = null;
        set({ connecting: false });
      });
    return pendingHealth;
  },

  loadExample: (originalText, replies) => {
    activeReviewAbort?.abort();
    activeFullAbort?.abort();
    set({
      stage: 1,
      requestId: createRequestId('demo'),
      revision: 0,
      originalText,
      replies: replies.map((r, i) => ({ label: `R${i + 1}`, text: r.text })),
      reviewResult: null,
      isLoading: false,
      fullUpgradePending: false,
      fullUpgradeNote: null,
      manualEdits: {},
      approvals: {},
      proposedItems: [],
      conflictResolutions: {},
      lastCheckResponse: null,
      lastLatencyMs: null,
      activeHighlight: null,
      error: null,
      lastReplySummary: null,
      draftNotice: null,
      pendingApprovalPrompt: null,
    });
  },

  restoreDraft: async (draft) => {
    activeReviewAbort?.abort();
    activeFullAbort?.abort();
    const approvalCount = draft.approvals.length;
    // Approval snapshots are untrusted input: preserve no active approval state.
    const safeManualEdits = Object.fromEntries(
      Object.entries(draft.manualEdits).filter(([key]) => key !== '__approved_brief__')
    );
    set({
      stage: 1,
      requestId: createRequestId('draft'),
      revision: 0,
      originalText: draft.originalBrief,
      replies: draft.replies.map((reply, index) => ({ label: `R${index + 1}`, text: reply.text })),
      reviewResult: null,
      fullUpgradePending: false,
      fullUpgradeNote: null,
      manualEdits: safeManualEdits,
      approvals: {},
      proposedItems: draft.proposedItems.map((item) => ({ ...item, validationState: 'proposed', findings: [] })),
      conflictResolutions: {},
      lastCheckResponse: null,
      lastLatencyMs: null,
      activeHighlight: null,
      isLoading: false,
      error: null,
      pendingApprovalPrompt: null,
      lastReplySummary: null,
      draftNotice: approvalCount > 0
        ? `${approvalCount} saved approval snapshot${approvalCount === 1 ? '' : 's'} were not trusted or restored. Fresh review is running; verify each quote and explicitly approve again.`
        : 'Draft loaded on this device. Fresh review is running before restored items can be reviewed.',
    });
    await get().analyzeRequest({ bumpRevision: false });
  },

  applyReviewResponse: (resp) => {
    const state = get();
    if (!isResponseFresh(resp, state.requestId, state.revision)) {
      return false;
    }
    set({
      reviewResult: resp,
      lastLatencyMs: resp.latency_ms.total,
      isLoading: false,
      error: null,
    });
    return true;
  },

  applyFullUpgradeQuestions: (resp) => {
    const state = get();
    if (!isResponseFresh(resp, state.requestId, state.revision)) {
      return false;
    }
    if (!state.reviewResult) {
      set({
        reviewResult: resp,
        fullUpgradePending: false,
        fullUpgradeNote: resp.fallbacks.llm_used
          ? 'Local AI refined open questions.'
          : resp.fallbacks.llm_fallback_reason || 'Fell back to deterministic templates.',
        lastLatencyMs: resp.latency_ms.total,
      });
      return true;
    }

    // Merge ONLY validated question drafts for open fields; preserve manual edits & rules evidence
    const openFieldIds = new Set(state.reviewResult.open_decisions.map((d) => d.field_id));
    const currentQuestions = state.reviewResult.questions;
    const mergedQuestions = currentQuestions.map((existingQ) => {
      if (!openFieldIds.has(existingQ.field_id)) return existingQ;
      const upgraded = resp.questions.find(
        (nq) => nq.field_id === existingQ.field_id && nq.origin === 'ollama'
      );
      if (!upgraded) return existingQ;
      // Never overwrite deterministic conflict quotes
      if (existingQ.reason === 'conflict') return existingQ;
      return upgraded;
    });

    set({
      reviewResult: {
        ...state.reviewResult,
        mode_requested: resp.mode_requested,
        mode_effective: resp.mode_effective,
        questions: mergedQuestions,
        ml_matches: resp.ml_matches,
        fallbacks: resp.fallbacks,
        latency_ms: resp.latency_ms,
      },
      fullUpgradePending: false,
      fullUpgradeNote: resp.fallbacks.llm_used
        ? 'Local AI refined open question wording.'
        : `Local AI unavailable (${resp.fallbacks.llm_fallback_reason ?? 'template fallback'}); kept rules-only questions.`,
      lastLatencyMs: resp.latency_ms.total,
    });
    return true;
  },

  analyzeRequest: async (opts = {}) => {
    const state = get();
    const trimmed = state.originalText.trim();
    if (!trimmed) {
      set({ error: 'Paste a client website request before analyzing.' });
      return;
    }

    activeReviewAbort?.abort();
    activeFullAbort?.abort();

    const nextRevision = opts.bumpRevision ? state.revision + 1 : state.revision;
    const reqId = createRequestId('rev');
    const desiredMode = state.mode;
    const controller = new AbortController();
    activeReviewAbort = controller;

    set({
      requestId: reqId,
      pendingApprovalPrompt: null,
      revision: nextRevision,
      isLoading: true,
      fullUpgradePending: false,
      fullUpgradeNote: null,
      error: null,
    });

    try {
      // Always render deterministic rules_only immediately first
      const sendReview = () => postReview(
        {
          request_id: reqId,
          revision: nextRevision,
          original_text: state.originalText,
          replies: state.replies,
          mode: 'rules_only',
        },
        controller.signal
      );
      // Only the stateless analysis can be retried. Never replay approvals or exports.
      let rulesResp: ReviewResponse;
      try {
        rulesResp = await sendReview();
      } catch (error) {
        if (!transient(error) || controller.signal.aborted) throw error;
        await get().checkBackendHealth();
        if (controller.signal.aborted || get().requestId !== reqId) return;
        if (!get().health) throw new ApiError(CONNECTION_ERROR, { isOffline: true });
        rulesResp = await sendReview();
      }
      if (controller.signal.aborted) return;
      if (!get().health && !get().connecting) void get().checkBackendHealth();

      if (!isResponseFresh(rulesResp, get().requestId, get().revision)) {
        return;
      }

      const prunedApprovals = pruneAffectedApprovals(
        get().approvals,
        rulesResp,
        opts.affectedSourceIndices ?? [],
        state.reviewResult ?? undefined
      );

      // Re-mark any proposed items older than current revision
      const nextProposed = get().proposedItems.map((p) =>
        p.citedRevision !== rulesResp.revision && p.validationState === 'supported'
          ? { ...p, validationState: 'proposed' as const }
          : p
      );

      set({
        reviewResult: rulesResp,
        approvals: prunedApprovals,
        proposedItems: nextProposed,
        lastLatencyMs: rulesResp.latency_ms.total,
        isLoading: false,
        stage: get().stage === 1 ? 2 : get().stage,
        error: null,
      });

      // Background `full` mode upgrade: merge ONLY validated open questions for matching reqId+revision
      if (desiredMode === 'full') {
        const fullController = new AbortController();
        activeFullAbort = fullController;
        set({ fullUpgradePending: true, fullUpgradeNote: 'Refining open questions with local AI…' });

        postReview(
          {
            request_id: reqId,
            revision: nextRevision,
            original_text: get().originalText,
            replies: get().replies,
            mode: 'full',
          },
          fullController.signal
        )
          .then((fullResp) => {
            get().applyFullUpgradeQuestions(fullResp);
          })
          .catch(() => {
            // Only update note if still on the same request/revision
            if (get().requestId === reqId && get().revision === nextRevision) {
              set({
                fullUpgradePending: false,
                fullUpgradeNote: 'Local AI upgrade unavailable — kept deterministic questions.',
              });
            }
          });
      }
    } catch (err) {
      if (controller.signal.aborted) return;
      if (get().requestId !== reqId) return;
      const msg = transient(err) ? CONNECTION_ERROR : err instanceof ApiError ? err.message : 'Analysis failed.';
      if (transient(err)) set({ health: null, healthError: CONNECTION_ERROR });
      set({ isLoading: false, error: msg });
    }
  },

  addReply: async (text) => {
    const clean = text.trim();
    if (!clean) return;
    const previousReview = get().reviewResult;
    const previousApprovals = get().approvals;
    const expectedRevision = get().revision + 1;
    const prevReplies = get().replies;
    const newIndex = prevReplies.length + 1;
    const nextReplies = [...prevReplies, { label: `R${newIndex}`, text: clean }];
    set({ replies: nextReplies, activeHighlight: null, lastReplySummary: null });
    await get().analyzeRequest({ bumpRevision: true, affectedSourceIndices: [newIndex] });
    const state = get();
    if (state.revision === expectedRevision && state.reviewResult?.revision === expectedRevision) {
      set({
        lastReplySummary: buildReplyDiffSummary(
          'added',
          previousReview,
          state.reviewResult,
          previousApprovals,
          state.approvals
        ),
      });
    }
  },

  updateReply: async (index, text) => {
    const clean = text.trim();
    if (!clean) return;
    const previousReview = get().reviewResult;
    const previousApprovals = get().approvals;
    const expectedRevision = get().revision + 1;
    const nextReplies = get().replies.map((r, i) =>
      i === index ? { ...r, text: clean, label: `R${i + 1}` } : { ...r, label: `R${i + 1}` }
    );
    set({ replies: nextReplies, activeHighlight: null, lastReplySummary: null });
    // source_index is 1-based for replies
    await get().analyzeRequest({ bumpRevision: true, affectedSourceIndices: [index + 1] });
    const state = get();
    if (state.revision === expectedRevision && state.reviewResult?.revision === expectedRevision) {
      set({
        lastReplySummary: buildReplyDiffSummary(
          'edited',
          previousReview,
          state.reviewResult,
          previousApprovals,
          state.approvals
        ),
      });
    }
  },

  deleteReply: async (index) => {
    const previousReview = get().reviewResult;
    const previousApprovals = get().approvals;
    const expectedRevision = get().revision + 1;
    const deletedSourceIndex = index + 1;
    const remaining = get().replies.filter((_, i) => i !== index);
    const reindexed = remaining.map((r, i) => ({ label: `R${i + 1}`, text: r.text }));
    // Any reply at or after the deleted index shifts source_index; reopen all >= deletedSourceIndex
    const shiftedIndices = [];
    for (let s = deletedSourceIndex; s <= get().replies.length; s += 1) {
      shiftedIndices.push(s);
    }
    set({ replies: reindexed, activeHighlight: null, lastReplySummary: null });
    await get().analyzeRequest({ bumpRevision: true, affectedSourceIndices: shiftedIndices });
    const state = get();
    if (state.revision === expectedRevision && state.reviewResult?.revision === expectedRevision) {
      set({
        lastReplySummary: buildReplyDiffSummary(
          'deleted',
          previousReview,
          state.reviewResult,
          previousApprovals,
          state.approvals
        ),
      });
    }
  },

  setManualEdit: (fieldId, text) => {
    set((s) => ({
      manualEdits: { ...s.manualEdits, [fieldId]: text },
    }));
  },

  clearManualEdit: (fieldId) => {
    set((s) => {
      const next = { ...s.manualEdits };
      delete next[fieldId];
      return { manualEdits: next };
    });
  },

  addProposedItem: async (fieldId, text, evidenceIds) => {
    const state = get();
    const id = createRequestId('prop');
    const cleanText = text.trim();
    const newItem: ProposedItem = {
      id,
      fieldId,
      text: cleanText,
      evidenceIds,
      citedRevision: state.revision,
      createdAt: Date.now(),
      validationState: 'checking',
      findings: [],
    };
    set((s) => ({ proposedItems: [newItem, ...s.proposedItems] }));

    if (!state.reviewResult) {
      const fallback: ProposedItem = { ...newItem, validationState: 'proposed' };
      set((s) => ({
        proposedItems: s.proposedItems.map((p) => (p.id === id ? fallback : p)),
      }));
      return fallback;
    }

    const reqId = createRequestId('chk');
    const checkItem: CheckItem = {
      id,
      field_id: fieldId,
      text: cleanText,
      evidence_ids: evidenceIds,
      cited_revision: state.revision,
      human_approved: false,
    };

    try {
      const checkResp = await postCheck({
        request_id: reqId,
        revision: state.revision,
        latest_revision: state.revision,
        original_text: state.originalText,
        replies: state.replies,
        evidence: state.reviewResult.evidence,
        conflicts: state.reviewResult.conflicts,
        items: [checkItem],
      });

      // Stale-response guard on /check
      if (get().requestId !== state.requestId || !isResponseFresh(checkResp, reqId, get().revision)) {
        return newItem;
      }

      const relevant = checkResp.findings.filter((f) => f.item_id === id || f.item_id === null);
      const hasBlock = relevant.some((f) => f.severity === 'block');
      const updated: ProposedItem = {
        ...newItem,
        validationState: hasBlock ? 'blocked' : 'supported',
        findings: relevant,
      };
      set((s) => ({
        lastCheckResponse: checkResp,
        proposedItems: s.proposedItems.map((p) => (p.id === id ? updated : p)),
      }));
      return updated;
    } catch {
      const fallback: ProposedItem = {
        ...newItem,
        validationState: 'proposed',
        findings: [
          {
            item_id: id,
            severity: 'warn',
            code: 'CHECK_UNAVAILABLE',
            message: 'Could not reach /check right now — item kept in Proposed.',
            field_id: fieldId,
            evidence_id: null,
          },
        ],
      };
      set((s) => ({
        proposedItems: s.proposedItems.map((p) => (p.id === id ? fallback : p)),
      }));
      return fallback;
    }
  },

  removeProposedItem: (itemId) => {
    set((s) => {
      const nextApprovals = { ...s.approvals };
      delete nextApprovals[itemId];
      return {
        proposedItems: s.proposedItems.filter((p) => p.id !== itemId),
        approvals: nextApprovals,
      };
    });
  },

  requestApproveItem: async ({
    itemId,
    fieldId,
    text,
    evidenceIds,
    sourceIndex,
    explicitHumanConfirm = false,
  }) => {
    const state = get();
    if (!state.reviewResult) {
      return { status: 'blocked', findings: [] };
    }
    const reqId = createRequestId('apr');
    const checkItem: CheckItem = {
      id: itemId,
      field_id: fieldId,
      text,
      evidence_ids: evidenceIds,
      cited_revision: state.revision,
      human_approved: explicitHumanConfirm,
    };

    try {
      const checkResp = await postCheck({
        request_id: reqId,
        revision: state.revision,
        latest_revision: state.revision,
        original_text: state.originalText,
        replies: state.replies,
        evidence: state.reviewResult.evidence,
        conflicts: state.reviewResult.conflicts,
        items: [checkItem],
      });

      if (get().requestId !== state.requestId || !isResponseFresh(checkResp, reqId, get().revision)) {
        return { status: 'blocked', findings: [] };
      }

      set({ lastCheckResponse: checkResp });
      const evalResult = evaluateApprovalCheck(checkResp.findings, itemId);

      if (evalResult.hasBlock) {
        return { status: 'blocked', findings: evalResult.blockFindings };
      }

      // Hard invariant: NEEDS_HUMAN_APPROVAL (or UNCERTAIN_EVIDENCE) refuses silent auto-approval
      if (evalResult.requiresExplicitConfirmation && !explicitHumanConfirm) {
        set({
          pendingApprovalPrompt: {
            itemId,
            fieldId,
            text,
            evidenceIds,
            sourceIndex,
            findings: evalResult.warnFindings,
          },
        });
        return { status: 'needs_confirmation', findings: evalResult.warnFindings };
      }

      set((s) => ({
        pendingApprovalPrompt: null,
        approvals: {
          ...s.approvals,
          [itemId]: {
            itemId,
            fieldId,
            sourceIndex,
            evidenceIds,
            approvedAtRevision: s.revision,
            text,
            humanConfirmed: true,
          },
        },
      }));
      return { status: 'approved', findings: evalResult.warnFindings };
    } catch (err) {
      const msg = err instanceof ApiError ? err.message : 'Verification check failed.';
      set({ error: msg });
      return { status: 'blocked', findings: [] };
    }
  },

  confirmPendingApproval: () => {
    const prompt = get().pendingApprovalPrompt;
    if (!prompt) return;
    set((s) => ({
      pendingApprovalPrompt: null,
      approvals: {
        ...s.approvals,
        [prompt.itemId]: {
          itemId: prompt.itemId,
          fieldId: prompt.fieldId,
          sourceIndex: prompt.sourceIndex,
          evidenceIds: prompt.evidenceIds,
          approvedAtRevision: s.revision,
          text: prompt.text,
          humanConfirmed: true,
        },
      },
    }));
  },

  revokeApproval: (itemId) => {
    set((s) => {
      const next = { ...s.approvals };
      delete next[itemId];
      return { approvals: next };
    });
  },

  setConflictResolution: (conflictId, fieldId, choice, note = '') => {
    set((s) => ({
      conflictResolutions: {
        ...s.conflictResolutions,
        [conflictId]: {
          conflictId,
          fieldId,
          choice,
          note,
          resolvedAtRevision: s.revision,
        },
      },
    }));
  },

  resetSession: () => {
    activeReviewAbort?.abort();
    activeFullAbort?.abort();
    set({
      stage: 1,
      requestId: createRequestId('reset'),
      revision: 0,
      originalText: '',
      replies: [],
      reviewResult: null,
      fullUpgradePending: false,
      fullUpgradeNote: null,
      manualEdits: {},
      approvals: {},
      proposedItems: [],
      conflictResolutions: {},
      lastCheckResponse: null,
      lastLatencyMs: null,
      activeHighlight: null,
      isLoading: false,
      error: null,
      pendingApprovalPrompt: null,
      lastReplySummary: null,
      draftNotice: null,
    });
  },
}));
