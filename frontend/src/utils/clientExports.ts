import type { EvidenceRecord } from '../types/api';
import type { ApprovalRecord } from './exportBuilders';

export function buildClientApprovedMarkdown(
  approvedItems: ApprovalRecord[],
  exclusions: EvidenceRecord[],
  evidence: EvidenceRecord[]
): string {
  const evidenceById = new Map(evidence.map((record) => [record.id, record]));
  const lines = ['# BriefReady — Approved Project Brief', '', '## Approved scope', ''];
  if (!approvedItems.length) lines.push('_No items explicitly approved yet._');
  for (const item of approvedItems) {
    lines.push(`- **${item.text}**`);
    const citations = item.evidenceIds.map((id) => evidenceById.get(id)).filter((record) => record?.quote);
    for (const citation of citations) lines.push(`  - ${citation?.source_label ?? `Source ${citation?.source_index ?? 'unknown'}`}: “${citation?.quote}”`);
  }
  lines.push('', '## Excluded scope', '');
  if (!exclusions.length) lines.push('_No explicit exclusions._');
  for (const item of exclusions) lines.push(`- ${item.value || item.quote || 'Excluded item'} — “${item.quote ?? ''}”`);
  return lines.join('\n');
}
