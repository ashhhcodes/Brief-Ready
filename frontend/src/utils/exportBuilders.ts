import type {
  CheckFinding,
  ConflictRecord,
  DraftBriefItem,
  EvidenceRecord,
  QuestionItem,
} from '../types/api';

export interface ProposedItem {
  id: string;
  fieldId: string;
  text: string;
  evidenceIds: string[];
  citedRevision: number;
  createdAt: number;
  /** 'proposed' = awaiting/blocked from verified checklist; 'supported' = passed /check with no block findings */
  validationState: 'checking' | 'proposed' | 'supported' | 'blocked';
  findings: CheckFinding[];
}

export interface ApprovalRecord {
  itemId: string;
  fieldId: string;
  sourceIndex: number | null;
  evidenceIds: string[];
  approvedAtRevision: number;
  text: string;
  /** Explicitly confirmed by human reviewer after viewing evidence (never auto-set) */
  humanConfirmed: boolean;
}

export interface ExportBundle {
  approvedItems: ApprovalRecord[];
  exclusions: EvidenceRecord[];
  pendingBrief: DraftBriefItem[];
  openConflicts: ConflictRecord[];
  questions: QuestionItem[];
}

/**
 * Determine whether an approval is valid for export.
 * Excludes stale revisions, open-conflict fields, unconfirmed items, or blocked proposed edits.
 */
export function isApprovalExportEligible(
  approval: ApprovalRecord,
  latestRevision: number,
  openConflictFields: Set<string>,
  proposedById: Map<string, ProposedItem>,
  excludedEvidenceIds: Set<string>
): boolean {
  if (!approval.humanConfirmed) return false;
  if (approval.approvedAtRevision !== latestRevision) return false;
  if (openConflictFields.has(approval.fieldId)) return false;
  if (approval.evidenceIds.some((id) => excludedEvidenceIds.has(id))) return false;
  const maybeProposed = proposedById.get(approval.itemId);
  if (maybeProposed && maybeProposed.validationState !== 'supported') return false;
  return true;
}

/**
 * Export Builder #1: Approved Brief ONLY.
 * Never leaks Proposed, unapproved, stale, conflicted, or Excluded items into the Approved Checklist.
 */
export function buildApprovedBriefText(bundle: ExportBundle): string {
  const lines: string[] = [];
  lines.push('BriefReady — Approved Project Brief');
  lines.push('===================================');
  lines.push('');

  lines.push('Approved Deliverables & Commitments:');
  if (bundle.approvedItems.length === 0) {
    lines.push('- (No items explicitly approved yet.)');
  } else {
    for (const item of bundle.approvedItems) {
      lines.push(`- [Approved] ${item.text} (${item.fieldId})`);
    }
  }
  lines.push('');

  lines.push('Explicit Exclusions (Out of Scope):');
  if (bundle.exclusions.length === 0) {
    lines.push('- (None specified.)');
  } else {
    for (const excl of bundle.exclusions) {
      lines.push(`- [Excluded] ${excl.value || excl.quote} — "${excl.quote}"`);
    }
  }
  lines.push('');

  lines.push('Pending Decisions (To be confirmed):');
  if (bundle.openConflicts.length === 0 && bundle.pendingBrief.length === 0) {
    lines.push('- (All items resolved.)');
  } else {
    for (const cf of bundle.openConflicts) {
      lines.push(
        `- [Conflict — ${cf.field_id}] "${cf.existing_quote}" vs "${cf.incoming_quote}" (To be confirmed)`
      );
    }
    for (const row of bundle.pendingBrief) {
      lines.push(`- [${row.status === 'unclear' ? 'Unclear' : 'Missing'}] ${row.label}: To be confirmed`);
    }
  }

  return lines.join('\n');
}

/**
 * Export Builder #2: Open Clarification Questions ONLY (max 5, conflicts first).
 */
export function buildOpenQuestionsText(questions: QuestionItem[]): string {
  const lines: string[] = [];
  lines.push('Hi — a few quick questions before we lock the website brief:');
  lines.push('');

  if (questions.length === 0) {
    lines.push('No open questions remaining.');
    return lines.join('\n');
  }

  questions.slice(0, 5).forEach((q, idx) => {
    const tag = q.reason === 'conflict' ? '[Conflict] ' : '';
    lines.push(`${idx + 1}. ${tag}${q.question}`);
  });

  return lines.join('\n');
}

/**
 * Safe helper to evaluate whether a /check response permits human approval.
 * A passing /check can still include NEEDS_HUMAN_APPROVAL (warn) — never auto-approve!
 */
export function evaluateApprovalCheck(findings: CheckFinding[], itemId: string): {
  hasBlock: boolean;
  requiresExplicitConfirmation: boolean;
  blockFindings: CheckFinding[];
  warnFindings: CheckFinding[];
} {
  const relevant = findings.filter((f) => f.item_id === itemId || f.item_id === null);
  const blockFindings = relevant.filter((f) => f.severity === 'block');
  const warnFindings = relevant.filter((f) => f.severity === 'warn');
  const requiresExplicitConfirmation = warnFindings.some(
    (f) => f.code === 'NEEDS_HUMAN_APPROVAL' || f.code === 'UNCERTAIN_EVIDENCE'
  );
  return {
    hasBlock: blockFindings.length > 0,
    requiresExplicitConfirmation,
    blockFindings,
    warnFindings,
  };
}
