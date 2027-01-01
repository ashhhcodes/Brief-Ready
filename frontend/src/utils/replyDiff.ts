import { FIELD_LABELS, type ConflictRecord, type ReviewResponse } from '../types/api';
import type { ApprovalRecord } from './exportBuilders';

export type ReplyAction = 'added' | 'edited' | 'deleted';

export interface ReplyDiffCategory {
  count: number;
  fields: string[];
}

export interface ReplyDiffSummary {
  action: ReplyAction;
  closedQuestions: string[];
  resolvedFields: string[];
  conflictsOpened: ReplyDiffCategory;
  conflictsCleared: ReplyDiffCategory;
  reopenedApprovals: ReplyDiffCategory;
  awaitingConfirmation: number;
  openRemaining: number;
}

function fieldLabel(fieldId: string): string {
  return FIELD_LABELS[fieldId] ?? fieldId;
}

function activeConflicts(review: ReviewResponse | null): ConflictRecord[] {
  return review?.conflicts.filter((conflict) => conflict.resolution_status === 'open') ?? [];
}

function conflictKey(conflict: ConflictRecord): string {
  return [
    conflict.field_id,
    conflict.kind,
    conflict.existing_source_index,
    conflict.incoming_source_index,
    conflict.existing_quote,
    conflict.incoming_quote,
  ].join('|');
}

function category(conflicts: ConflictRecord[]): ReplyDiffCategory {
  return {
    count: conflicts.length,
    fields: [...new Set(conflicts.map((conflict) => fieldLabel(conflict.field_id)))],
  };
}

export function buildReplyDiffSummary(
  action: ReplyAction,
  prevReview: ReviewResponse | null,
  nextReview: ReviewResponse,
  prevApprovals: Record<string, ApprovalRecord>,
  nextApprovals: Record<string, ApprovalRecord>
): ReplyDiffSummary {
  const previousConflicts = activeConflicts(prevReview);
  const nextConflicts = activeConflicts(nextReview);
  const previousConflictKeys = new Set(previousConflicts.map(conflictKey));
  const nextConflictKeys = new Set(nextConflicts.map(conflictKey));
  const conflictsOpened = nextConflicts.filter((conflict) => !previousConflictKeys.has(conflictKey(conflict)));
  const conflictsCleared = previousConflicts.filter((conflict) => !nextConflictKeys.has(conflictKey(conflict)));

  const previousOpenFields = new Set([
    ...(prevReview?.open_decisions.map((decision) => decision.field_id) ?? []),
    ...previousConflicts.map((conflict) => conflict.field_id),
  ]);
  const nextOpenFields = new Set([
    ...nextReview.open_decisions.map((decision) => decision.field_id),
    ...nextConflicts.map((conflict) => conflict.field_id),
  ]);
  const closedFields = [...previousOpenFields].filter((fieldId) => !nextOpenFields.has(fieldId));
  const closedQuestions = (prevReview?.questions ?? [])
    .filter((question) => closedFields.includes(question.field_id))
    .map((question) => question.question);
  const resolvedFields = closedFields
    .filter((fieldId) =>
      nextReview.evidence.some(
        (record) => record.field_id === fieldId && (record.status === 'confirmed' || record.status === 'excluded')
      )
    )
    .map(fieldLabel);

  const reopened = Object.entries(prevApprovals)
    .filter(([key, approval]) => {
      const retained = nextApprovals[key];
      return approval.humanConfirmed && (!retained || !retained.humanConfirmed);
    })
    .map(([, approval]) => approval.fieldId);

  const awaitingConfirmation = nextReview.checklist.filter((task) => {
    if (task.status !== 'proposed' || task.approved_by_human) return false;
    const approval = nextApprovals[task.id];
    return !approval?.humanConfirmed || approval.approvedAtRevision !== nextReview.revision;
  }).length;

  return {
    action,
    closedQuestions,
    resolvedFields,
    conflictsOpened: category(conflictsOpened),
    conflictsCleared: category(conflictsCleared),
    reopenedApprovals: {
      count: reopened.length,
      fields: [...new Set(reopened.map(fieldLabel))],
    },
    awaitingConfirmation,
    openRemaining: nextReview.open_decisions.length,
  };
}
