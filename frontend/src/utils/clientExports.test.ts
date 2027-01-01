import { describe, expect, it } from 'vitest';
import type { EvidenceRecord } from '../types/api';
import type { ApprovalRecord } from './exportBuilders';
import { buildClientApprovedMarkdown } from './clientExports';

const approval: ApprovalRecord = { itemId: 'task-pages', fieldId: 'pages', sourceIndex: 0, evidenceIds: ['ev-pages'], approvedAtRevision: 2, text: 'Build Home and Contact', humanConfirmed: true };
const evidence: EvidenceRecord = { id: 'ev-pages', field_id: 'pages', status: 'confirmed', value: 'Home and Contact', quote: 'Build Home and Contact', span: { start: 0, end: 22 }, source_index: 0, source_label: 'Original', has_negation: false, has_condition: false, qualifier: null, confidence: 1, origin: 'rules', needs_review: false };
const exclusion: EvidenceRecord = { ...evidence, id: 'ev-no-payments', field_id: 'exclusions', status: 'excluded', value: 'online payments', quote: 'No online payments', span: { start: 0, end: 18 } };

describe('client Approved Brief markdown', () => {
  it('keeps only approved requirements and separate exclusions', () => {
    const text = buildClientApprovedMarkdown([approval], [exclusion], [evidence, exclusion]);
    expect(text).toContain('Build Home and Contact');
    expect(text).toContain('Original: “Build Home and Contact”');
    expect(text).toContain('## Excluded scope');
    expect(text).toContain('No online payments');
    expect(text).not.toMatch(/proposed|open question|should we|awaiting review/i);
  });
});
