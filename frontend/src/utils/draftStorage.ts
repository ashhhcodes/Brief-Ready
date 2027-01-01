import type { ReplyInput } from '../types/api';
import type { ApprovalRecord, ProposedItem } from './exportBuilders';

export interface BriefReadyDraft {
  schemaVersion: 1;
  app: 'BriefReady';
  savedAt: string;
  originalBrief: string;
  replies: ReplyInput[];
  manualEdits: Record<string, string>;
  proposedItems: ProposedItem[];
  approvals: ApprovalRecord[];
}

const MAX_DRAFT_BYTES = 1_000_000;
const isObject = (value: unknown): value is Record<string, unknown> =>
  typeof value === 'object' && value !== null && !Array.isArray(value);
const isStringArray = (value: unknown): value is string[] =>
  Array.isArray(value) && value.every((item) => typeof item === 'string');

export function createDraftSnapshot(input: Omit<BriefReadyDraft, 'app' | 'schemaVersion' | 'savedAt'>, savedAt = new Date()): BriefReadyDraft {
  return { app: 'BriefReady', schemaVersion: 1, savedAt: savedAt.toISOString(), ...input };
}

export function parseDraftText(text: string): BriefReadyDraft {
  if (new TextEncoder().encode(text).byteLength > MAX_DRAFT_BYTES) throw new Error('Draft file is larger than 1 MB.');
  let value: unknown;
  try { value = JSON.parse(text); } catch { throw new Error('This file is not valid JSON.'); }
  if (!isObject(value)) throw new Error('This draft has an invalid shape.');
  if (value.app !== 'BriefReady' || value.schemaVersion !== 1) throw new Error('This draft is not a supported BriefReady version.');
  if (typeof value.savedAt !== 'string' || !Number.isFinite(Date.parse(value.savedAt))) throw new Error('Draft savedAt is invalid.');
  if (typeof value.originalBrief !== 'string' || !Array.isArray(value.replies) || !isObject(value.manualEdits) || !Array.isArray(value.proposedItems) || !Array.isArray(value.approvals)) {
    throw new Error('This draft is missing required fields.');
  }
  if (!value.replies.every((reply) => isObject(reply) && typeof reply.label === 'string' && typeof reply.text === 'string')) {
    throw new Error('Draft replies are malformed.');
  }
  if (!Object.values(value.manualEdits).every((edit) => typeof edit === 'string')) throw new Error('Draft edits are malformed.');
  if (!value.proposedItems.every((item) => isObject(item) && typeof item.id === 'string' && typeof item.fieldId === 'string' && typeof item.text === 'string' && isStringArray(item.evidenceIds) && Number.isInteger(item.citedRevision) && Number.isFinite(item.createdAt) && ['checking', 'proposed', 'supported', 'blocked'].includes(String(item.validationState)) && Array.isArray(item.findings))) {
    throw new Error('Draft proposed items are malformed.');
  }
  if (!value.approvals.every((item) => isObject(item) && typeof item.itemId === 'string' && typeof item.fieldId === 'string' && (item.sourceIndex === null || Number.isInteger(item.sourceIndex)) && isStringArray(item.evidenceIds) && Number.isInteger(item.approvedAtRevision) && typeof item.text === 'string' && typeof item.humanConfirmed === 'boolean')) {
    throw new Error('Draft approval snapshots are malformed.');
  }
  return value as unknown as BriefReadyDraft;
}

export function isApprovalSnapshotUnverified(draft: BriefReadyDraft): boolean {
  return draft.approvals.length > 0;
}
