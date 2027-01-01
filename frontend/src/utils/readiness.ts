import type { ReviewResponse } from '../types/api';
import {
  isApprovalExportEligible,
  type ApprovalRecord,
  type ProposedItem,
} from './exportBuilders';

export interface ReadinessCounts {
  confirmed: number;
  awaitingReview: number;
  conflicts: number;
  missingTbc: number;
  blockedProposed: number;
}

export function selectReadinessCounts(
  review: ReviewResponse,
  approvals: Record<string, ApprovalRecord>,
  proposedItems: ProposedItem[]
): ReadinessCounts {
  const openConflictFields = new Set(
    review.conflicts.filter((conflict) => conflict.resolution_status === 'open').map((conflict) => conflict.field_id)
  );
  const proposedById = new Map(proposedItems.map((item) => [item.id, item]));
  const excludedEvidenceIds = new Set(review.evidence.filter((record) => record.status === 'excluded').map((record) => record.id));
  const approvedIds = new Set(Object.values(approvals)
    .filter((approval) => isApprovalExportEligible(approval, review.revision, openConflictFields, proposedById, excludedEvidenceIds))
    .map((approval) => approval.itemId));
  const missingFields = review.draft_brief
    .filter((item) => item.status === 'missing' || item.status === 'unclear')
    .filter((item) => !review.evidence.some((record) => record.field_id === item.field_id && record.status === 'confirmed' && record.quote !== null));

  return {
    confirmed: approvedIds.size,
    awaitingReview: review.checklist.filter((task) => task.status === 'proposed' && !openConflictFields.has(task.field_id) && !approvedIds.has(task.id)).length,
    conflicts: review.conflicts.filter((conflict) => conflict.resolution_status === 'open').length,
    missingTbc: missingFields.length,
    blockedProposed: proposedItems.filter((item) => item.validationState === 'blocked').length,
  };
}
